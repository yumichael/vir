from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from math import pow as float_power
from pathlib import Path
from shutil import which
from subprocess import DEVNULL, PIPE, Popen
from tempfile import TemporaryDirectory, TemporaryFile
from threading import Thread

import numpy as np
from numba import njit, prange

from vir.core.base.numeric_types import Matrix, Vector, at1
from vir.systems.grid_trees.cycle_video.cycle import CycleImage


@dataclass(frozen=True)
class VideoSettings:
    fps: float = 60
    frame_count: int = 480
    codec: str = 'hevc'
    pixel_format: str | None = None
    quality: float | None = None
    easing_exponent: float = 6


def _frame_offset(frame: int, frames: int, length: int, exponent: float) -> int:
    if exponent == 1:
        return round(Fraction(length * frame, frames)) % length
    if 2 * frame <= frames:
        displacement = (length / 2) * float_power(2 * frame / frames, exponent)
    else:
        displacement = length - (length / 2) * float_power(2 * (frames - frame) / frames, exponent)
    return round(displacement) % length


@njit
def _cycle_ranks(walk: Vector[np.int32], width: int, closed: bool = True) -> Vector[np.int32]:
    ranks = np.full(len(walk), -1, dtype=np.int32)
    previous = int(at1(walk, -1))
    for rank in range(len(walk)):
        pixel = int(at1(walk, rank))
        if pixel < 0 or pixel >= len(walk) or ranks[pixel] != -1:
            raise ValueError('The cycle must visit every pixel exactly once.')
        y, x = divmod(pixel, width)
        previous_y, previous_x = divmod(previous, width)
        if (rank != 0 or closed) and abs(y - previous_y) + abs(x - previous_x) != 1:
            raise ValueError('Consecutive traversal pixels must be four-neighbors, including wraparound for a cycle.')
        ranks[pixel] = rank
        previous = pixel
    return ranks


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
        case _:
            raise ValueError(f'Unsupported video codec {settings.codec!r}.')

    return [*encoder, '-pix_fmt', pixel_format, '-movflags', '+faststart']


def _show_encoding_progress(lines: Iterable[bytes], total: int) -> None:
    previous_frame = 0
    for line in lines:
        key, _, value = line.partition(b'=')
        if key == b'frame' and value.strip().isdigit():
            frame = int(value)
            if frame > previous_frame:
                print(f'\rEncoding {frame:,}/{total:,} frames ({frame * 100 // total}%)', end='', flush=True)
                previous_frame = frame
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
    if settings is None:
        settings = VideoSettings()
    path = Path(output).expanduser().absolute()
    options = _video_options(settings, path.suffix.lower())
    if path.exists():
        raise FileExistsError(f'Output already exists: {path}')
    binary = which(Path(ffmpeg).expanduser())
    if binary is None:
        raise FileNotFoundError('FFmpeg is required. Put it on PATH or pass its executable path as ffmpeg.')

    image, walk = cycle_image.pixels, cycle_image.walk
    if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8 or min(image.shape[:2]) < 2:
        raise ValueError('Expected a uint8 RGB image with both dimensions at least 2.')
    height, width = image.shape[:2]
    if walk.shape != (height * width,) or walk.dtype != np.int32:
        raise ValueError('Expected one int32 cycle index per pixel.')
    if settings.codec == 'hevc' and (min(height, width) < 16 or height % 2 or width % 2):
        raise ValueError('HEVC via libx265 requires even dimensions of at least 16 pixels.')
    ranks = _cycle_ranks(walk, width, cycle_image.closed)
    colors = image.reshape(-1, 3)[walk]
    frame = np.empty_like(colors, order='C')
    frame_bytes = memoryview(frame).cast('B')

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
                print(f'Encoding 0/{settings.frame_count:,} frames (0%)', end='', flush=True)
                progress_thread = Thread(target=_show_encoding_progress, args=(encoder.stdout, settings.frame_count))
                progress_thread.start()
            pipe_closed_early = False
            try:
                try:
                    previous_step = -1
                    for k in range(settings.frame_count):
                        step = _frame_offset(k, settings.frame_count, len(walk), settings.easing_exponent)
                        if step != previous_step:
                            _shift_frame(colors, ranks, step, frame)
                            previous_step = step
                        encoder.stdin.write(frame_bytes)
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
