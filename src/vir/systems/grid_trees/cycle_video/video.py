from bisect import bisect_left
from collections.abc import Iterable, Iterator
from contextlib import suppress
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from math import pow as float_power
from pathlib import Path
from shutil import which
from subprocess import DEVNULL, PIPE, Popen
from sys import modules
from tempfile import TemporaryDirectory, TemporaryFile
from threading import Thread

import numpy as np
from numba import njit, prange

from vir.core.base.numeric_types import Array3D, Matrix, Vector, at1
from vir.systems.grid_trees.cycle_video.cycle import CycleImage
from vir.systems.grid_trees.cycle_video.cycle import cycle_ranks as _cycle_ranks
from vir.systems.grid_trees.cycle_video.motion import CycleAnimation


@dataclass(frozen=True)
class VideoSettings:
    fps: float = 60
    frame_count: int = 480
    codec: str = 'hevc'
    pixel_format: str | None = None
    quality: float | None = None
    easing_exponent: float = 6


def _eased_steps(frame: int, frames: int, length: int, exponent: float) -> int:
    if frame == 0:
        return 0
    if frame == frames:
        return length
    if exponent == 1:
        return round(Fraction(length * frame, frames))
    if abs(length) > 2**53:
        tail = min(frame, frames - frame)
        distance = Fraction(float_power(2 * tail / frames, exponent)) * length / 2
        return round(distance if 2 * frame <= frames else length - distance)
    if 2 * frame <= frames:
        displacement = (length / 2) * float_power(2 * frame / frames, exponent)
    else:
        displacement = length - (length / 2) * float_power(2 * (frames - frame) / frames, exponent)
    return round(displacement)


def _frame_offset(frame: int, frames: int, length: int, exponent: float) -> int:
    return _eased_steps(frame, frames, length, exponent) % length


@njit(parallel=True)
def _shift_frame(colors: Matrix[np.uint8], ranks: Vector[np.int32], step: int, output: Matrix[np.uint8]) -> None:
    # Write sequentially in raster order and read colors already packed in cycle order.
    length = len(ranks)
    for pixel in prange(length):
        index = int(at1(ranks, pixel)) - step
        if index < 0:
            index += length
        output[pixel, 0] = colors[index, 0]
        output[pixel, 1] = colors[index, 1]
        output[pixel, 2] = colors[index, 2]


def _video_options(settings: VideoSettings, suffix: str) -> list[str]:
    if type(settings.frame_count) is not int or settings.frame_count <= 0:
        raise ValueError('Frame count must be a positive integer.')
    if not isfinite(settings.fps) or settings.fps <= 0:
        raise ValueError('FPS must be finite and positive.')
    if not isfinite(settings.easing_exponent) or settings.easing_exponent <= 0:
        raise ValueError('Easing exponent must be finite and positive.')

    match settings.codec:
        case 'hevc':
            if suffix not in ('.mov', '.mp4'):
                raise ValueError('Use a .mov or .mp4 extension for HEVC.')
            pixel_format = settings.pixel_format or 'yuv420p'
            if pixel_format not in ('yuv420p', 'yuv420p10le'):
                raise ValueError('HEVC supports yuv420p or yuv420p10le for Apple playback.')
            quality = 18 if settings.quality is None else settings.quality
            if not 0 <= quality <= 51:
                raise ValueError('HEVC quality is a CRF value in [0, 51].')
            encoder = ['-c:v', 'libx265', '-preset', 'fast', '-crf', str(quality), '-tag:v', 'hvc1']
        case 'prores4444':
            if suffix != '.mov':
                raise ValueError('Use a .mov extension for ProRes 4444.')
            pixel_format = settings.pixel_format or 'yuv444p10le'
            if pixel_format not in ('yuv444p10le', 'yuva444p10le'):
                raise ValueError('ProRes 4444 supports yuv444p10le or yuva444p10le.')
            encoder = ['-c:v', 'prores_ks', '-profile:v', '4444']
            if settings.quality is not None:
                if not 1 <= settings.quality <= 31:
                    raise ValueError('ProRes quality is a qscale value in [1, 31].')
                encoder += ['-q:v', str(settings.quality)]
        case 'ffv1':
            if suffix != '.mkv':
                raise ValueError('Use a .mkv extension for lossless FFV1.')
            if settings.pixel_format not in (None, 'bgr0') or settings.quality is not None:
                raise ValueError('FFV1 uses lossless bgr0 with no quality setting.')
            return ['-c:v', 'ffv1', '-pix_fmt', 'bgr0']
        case _:
            raise ValueError(f'Unsupported video codec {settings.codec!r}.')

    return [*encoder, '-pix_fmt', pixel_format, '-movflags', '+faststart']


def _show_encoding_progress(lines: Iterable[bytes], total: int) -> None:
    handle = None
    # Reuse one Jupyter display because carriage returns only rewrite terminal output reliably.
    if 'ipykernel.zmqshell' in modules:
        from ipykernel.zmqshell import ZMQInteractiveShell
        from IPython.core.getipython import get_ipython
        from IPython.display import DisplayHandle

        if isinstance(get_ipython(), ZMQInteractiveShell):
            handle = DisplayHandle()

    initial = f'Encoding 0/{total:,} frames (0%)'
    if handle is None:
        print(initial, end='', flush=True)
    else:
        handle.display({'text/plain': initial}, raw=True)  # pyright: ignore[reportUnknownMemberType]

    previous_frame = 0
    for line in lines:
        key, _, value = line.partition(b'=')
        if key == b'frame' and value.strip().isdigit():
            frame = int(value)
            if frame > previous_frame:
                message = f'Encoding {frame:,}/{total:,} frames ({frame * 100 // total}%)'
                if handle is None:
                    print(f'\r{message}', end='', flush=True)
                else:
                    handle.update({'text/plain': message}, raw=True)  # pyright: ignore[reportUnknownMemberType]
                previous_frame = frame
    if handle is None:
        print(flush=True)


def save_cycle_video(
    cycle_image: CycleImage,
    output: str | Path,
    settings: VideoSettings | None = None,
    *,
    ffmpeg: str | Path = 'ffmpeg',
    show_progress: bool = False,
) -> Path:
    """Stream one traversal to FFmpeg and publish the completed video at a new path.

    With show_progress enabled, display FFmpeg's encoded frame count as it runs.
    """
    settings = VideoSettings() if settings is None else settings
    image, walk = cycle_image.pixels, cycle_image.walk
    height, width = _image_shape(image)
    if walk.shape != (height * width,) or walk.dtype != np.int32:
        raise ValueError('Expected one int32 cycle index per pixel.')

    def frames() -> Iterator[Array3D[np.uint8]]:
        ranks = _cycle_ranks(walk, width, cycle_image.closed, require_neighbors=cycle_image.require_neighbors)
        colors = image.reshape(-1, 3)[walk]
        frame = np.empty_like(colors, order='C')
        previous_step = -1
        for k in range(settings.frame_count):
            step = _frame_offset(k, settings.frame_count, len(walk), settings.easing_exponent)
            if step != previous_step:
                _shift_frame(colors, ranks, step, frame)
                previous_step = step
            yield frame.reshape(image.shape)

    return _encode_frames(frames(), output, settings, (height, width), settings.frame_count, ffmpeg, show_progress)


def _image_shape(image: Array3D[np.uint8]) -> tuple[int, int]:
    if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8 or min(image.shape[:2]) < 2:
        raise ValueError('Expected a uint8 RGB image with both dimensions at least 2.')
    return image.shape[:2]


def _encode_frames(
    frames: Iterable[Array3D[np.uint8]],
    output: str | Path,
    settings: VideoSettings,
    shape: tuple[int, int],
    frame_count: int,
    ffmpeg: str | Path,
    show_progress: bool,
) -> Path:
    path = Path(output).expanduser().absolute()
    options = _video_options(settings, path.suffix.lower())
    if path.exists():
        raise FileExistsError(f'Output already exists: {path}')
    binary = which(Path(ffmpeg).expanduser())
    if binary is None:
        raise FileNotFoundError('FFmpeg is required. Put it on PATH or pass its executable path as ffmpeg.')
    height, width = shape
    if settings.codec == 'hevc' and (min(height, width) < 16 or height % 2 or width % 2):
        raise ValueError('HEVC via libx265 requires even dimensions of at least 16 pixels.')

    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory, TemporaryFile() as stderr:
        temporary = Path(directory) / path.name
        progress_options = ['-progress', 'pipe:1'] if show_progress else []
        command = [
            binary,
            '-hide_banner',
            '-loglevel',
            'error',
            '-xerror',
            *progress_options,
            '-f',
            'rawvideo',
            '-pixel_format',
            'rgb24',
            '-video_size',
            f'{width}x{height}',
            '-framerate',
            str(settings.fps),
            '-i',
            'pipe:0',
            *options,
            str(temporary),
        ]
        with Popen(command, stdin=PIPE, stdout=PIPE if show_progress else DEVNULL, stderr=stderr) as encoder:
            assert encoder.stdin is not None
            progress_thread = None
            if show_progress:
                assert encoder.stdout is not None
                progress_thread = Thread(target=_show_encoding_progress, args=(encoder.stdout, frame_count))
                progress_thread.start()
            pipe_closed_early = False
            try:
                try:
                    for frame in frames:
                        encoder.stdin.write(memoryview(frame).cast('B'))
                    encoder.stdin.close()
                except BrokenPipeError:
                    pipe_closed_early = True
                    with suppress(BrokenPipeError):
                        encoder.stdin.close()
                status = encoder.wait()
            except BaseException:
                encoder.kill()
                with suppress(BrokenPipeError):
                    encoder.stdin.close()
                encoder.wait()
                raise
            finally:
                if progress_thread is not None:
                    progress_thread.join()
        if status or pipe_closed_early or not temporary.is_file():
            stderr.seek(0)
            details = stderr.read().decode(errors='replace').strip()
            raise RuntimeError(f'FFmpeg failed (exit status {status}). {details}')

        # Reserve the destination exclusively so another encode cannot overwrite it.
        path.touch(exist_ok=False)
        try:
            temporary.replace(path)
        except BaseException:
            path.unlink(missing_ok=True)
            raise
    return path


def _global_schedule(animation: CycleAnimation, settings: VideoSettings) -> tuple[tuple[int, ...], ...]:
    transitions = animation.transitions
    count = len(transitions)
    frames = settings.frame_count
    length = len(transitions[0].walk)
    if frames < count:
        raise ValueError('Supply at least one video frame per transition.')
    offsets = [_eased_steps(k, frames, length, settings.easing_exponent) for k in range(frames)]
    indices = [0]
    position = 0
    for segment, transition in enumerate(transitions[:-1], start=1):
        position += transition.steps
        first = indices[-1] + 1
        last = frames - count + segment
        above = bisect_left(offsets, position, first, last + 1)
        index = min(above, last)
        if index > first and position - offsets[index - 1] <= abs(offsets[index] - position):
            index -= 1
        indices.append(index)
    indices.append(frames)

    schedule: list[tuple[int, ...]] = []
    position = 0
    for i, transition in enumerate(transitions):
        relative = tuple(
            min(transition.steps, max(0, offset - position)) for offset in offsets[indices[i] + 1 : indices[i + 1]]
        )
        schedule.append((0, *relative))
        position += transition.steps
    return tuple(schedule)


def frame_schedule(
    animation: CycleAnimation,
    settings: VideoSettings,
    *,
    global_easing: bool | None = None,
) -> tuple[tuple[int, ...], ...]:
    """Return sampled, unwrapped relative steps for each transition.

    Every segment owns its start. The final segment also owns the endpoint
    for open and perceptual loops. An exact loop wraps to its first frame.
    For independent easing, explicit durations replace their share of the
    frame budget with the nearest whole number of frame intervals.
    """
    if type(settings.frame_count) is not int or settings.frame_count <= 0:
        raise ValueError('Frame count must be a positive integer.')
    if not isfinite(settings.fps) or settings.fps <= 0:
        raise ValueError('FPS must be finite and positive.')
    if not isfinite(settings.easing_exponent) or settings.easing_exponent <= 0:
        raise ValueError('Easing exponent must be finite and positive.')
    transitions = animation.transitions
    if not transitions:
        return ()
    compatible = animation.closure == 'traversal' and all(
        item.steps >= 0 and item.duration is None and item.easing_exponent is None for item in transitions
    )
    if global_easing and not compatible:
        raise ValueError('Global easing requires forward single-cycle offsets without transition timing overrides.')
    if compatible and global_easing is not False:
        return _global_schedule(animation, settings)

    extra = 0 if animation.exact_loop else 1
    count = len(transitions)
    budget = max(count, settings.frame_count - extra)
    schedule: list[tuple[int, ...]] = []
    for i, item in enumerate(transitions):
        intervals = (i + 1) * budget // count - i * budget // count
        if item.duration is not None:
            intervals = max(1, round(item.duration * settings.fps))
        samples = intervals + (extra if i == count - 1 else 0)
        exponent = settings.easing_exponent if item.easing_exponent is None else item.easing_exponent
        if animation.closure == 'retrace' and i >= count // 2:
            forward_steps = -item.steps
            schedule.append(
                tuple(
                    _eased_steps(intervals - k, intervals, forward_steps, exponent) - forward_steps
                    for k in range(samples)
                )
            )
        else:
            schedule.append(tuple(_eased_steps(k, intervals, item.steps, exponent) for k in range(samples)))
    return tuple(schedule)


def _animation_frames(
    animation: CycleAnimation,
    pixels: Array3D[np.uint8],
    schedule: tuple[tuple[int, ...], ...],
) -> Iterator[Array3D[np.uint8]]:
    if not schedule:
        yield np.ascontiguousarray(pixels)
        return

    current = np.array(pixels, copy=True, order='C')
    flat = current.reshape(-1, 3)
    colors = np.empty_like(flat)
    active_walk = None
    ranks = None
    for i, (transition, offsets) in enumerate(zip(animation.transitions, schedule, strict=True)):
        walk = transition.walk
        if walk is not active_walk:
            ranks = _cycle_ranks(walk, animation.shape[1])
            active_walk = walk
        assert ranks is not None
        np.take(flat, walk, axis=0, out=colors, mode='clip')
        previous_step = 0
        length = len(walk)
        for offset in offsets:
            step = offset % length
            if step != previous_step:
                _shift_frame(colors, ranks, step, flat)
                previous_step = step
            yield current
        if i < len(schedule) - 1:
            end = transition.steps % length
            if end != previous_step:
                _shift_frame(colors, ranks, end, flat)


def iter_cycle_frames(
    animation: CycleAnimation,
    pixels: Array3D[np.uint8],
    settings: VideoSettings,
    *,
    global_easing: bool | None = None,
) -> Iterator[Array3D[np.uint8]]:
    """Stream RGB frames. Copy a frame to retain it after advancing."""
    if _image_shape(pixels) != animation.shape:
        raise ValueError('The synthesized image must match the animation dimensions.')
    return _animation_frames(animation, pixels, frame_schedule(animation, settings, global_easing=global_easing))


def save_cycle_animation(
    animation: CycleAnimation,
    pixels: Array3D[np.uint8],
    output: str | Path,
    settings: VideoSettings | None = None,
    *,
    global_easing: bool | None = None,
    ffmpeg: str | Path = 'ffmpeg',
    show_progress: bool = False,
) -> Path:
    """Stream all transitions through the same encoder used by save_cycle_video."""
    settings = VideoSettings() if settings is None else settings
    if _image_shape(pixels) != animation.shape:
        raise ValueError('The synthesized image must match the animation dimensions.')
    schedule = frame_schedule(animation, settings, global_easing=global_easing)
    frame_count = sum(map(len, schedule)) or 1
    frames = _animation_frames(animation, pixels, schedule)
    return _encode_frames(frames, output, settings, animation.shape, frame_count, ffmpeg, show_progress)
