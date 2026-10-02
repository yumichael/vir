import sys
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import datetime
from time import perf_counter

_REPORTER_WIDTH = 16
_PHASE_WIDTH = 25
_EVENT_WIDTH = 6
_ELAPSED_WIDTH = 9
_TOTAL_WIDTH = 9


def _print_progress(message: str) -> None:
    stream = sys.stderr
    print(message, file=stream, flush=True)
    # ipykernel can queue the actual send behind the first flush's completion event.
    # A second flush waits behind that send before returning to the caller.
    _ = stream.flush()


def _is_snake_case_identifier(value: object) -> bool:
    return isinstance(value, str) and value.isidentifier() and value == value.lower()


def _format_seconds(value: float | None, width: int) -> str:
    text = '-' if value is None else f'{value:.3f}'
    return f'{text:>{width}}'


class ProgressReporter:
    """Report phased progress as aligned key-value records on stderr.

    Reporter and phase names are snake-case identifiers. Every reporter and phase
    emits a start record and a terminal ``done`` or ``failed`` record. Completed
    phases include both phase-local ``elapsed_s`` and reporter-wide ``total_s``
    durations measured by a monotonic clock. Every record includes the local
    absolute ``time`` with its UTC offset. Constructor width options are minimums
    and never truncate values.
    """

    def __init__(
        self,
        name: str,
        *,
        output: Callable[[str], None] = _print_progress,
        clock: Callable[[], float] = perf_counter,
        wall_clock: Callable[[], datetime] = datetime.now,
        reporter_width: int = _REPORTER_WIDTH,
        phase_width: int = _PHASE_WIDTH,
        event_width: int = _EVENT_WIDTH,
        elapsed_width: int = _ELAPSED_WIDTH,
        total_width: int = _TOTAL_WIDTH,
    ):
        assert _is_snake_case_identifier(name), f'Progress reporter names must be snake case: {name!r}'
        widths = {
            'reporter_width': reporter_width,
            'phase_width': phase_width,
            'event_width': event_width,
            'elapsed_width': elapsed_width,
            'total_width': total_width,
        }
        assert all(type(width) is int and width >= 0 for width in widths.values()), (
            f'Progress reporter column widths must be nonnegative integers: {widths!r}'
        )
        self.name: str = name
        self.output: Callable[[str], None] = output
        self.clock: Callable[[], float] = clock
        self.wall_clock: Callable[[], datetime] = wall_clock
        self.reporter_width: int = reporter_width
        self.phase_width: int = phase_width
        self.event_width: int = event_width
        self.elapsed_width: int = elapsed_width
        self.total_width: int = total_width
        self.timings: dict[str, float] = {}
        self._started_at: float = self.clock()
        self._finished: bool = False
        self._report(event='start', total=0.0)

    @contextmanager
    def phase(self, name: str) -> Generator[None]:
        assert not self._finished, 'Cannot start a phase after the progress reporter has finished'
        assert _is_snake_case_identifier(name), f'Progress phase names must be snake case: {name!r}'
        assert name not in self.timings, f'Progress phase names must be unique: {name!r}'

        started_at = self.clock()
        self._report(phase=name, event='start', total=started_at - self._started_at)
        try:
            yield
        except BaseException as error:
            finished_at = self.clock()
            self.timings[name] = finished_at - started_at
            self._finished = True
            self._report(
                phase=name,
                event='failed',
                elapsed=self.timings[name],
                total=finished_at - self._started_at,
                error=error,
            )
            self._report(event='failed', total=finished_at - self._started_at, error=error)
            raise
        else:
            finished_at = self.clock()
            self.timings[name] = finished_at - started_at
            self._report(
                phase=name,
                event='done',
                elapsed=self.timings[name],
                total=finished_at - self._started_at,
            )

    def finish(self) -> float:
        assert not self._finished, 'Progress reporter has already finished'
        self._finished = True
        total = self.clock() - self._started_at
        self._report(event='done', total=total)
        return total

    def _report(
        self,
        *,
        event: str,
        total: float,
        phase: str | None = None,
        elapsed: float | None = None,
        error: BaseException | None = None,
    ) -> None:
        fields = [
            f'[{self.name}]'.ljust(self.reporter_width),
            f'time={self.wall_clock().astimezone().isoformat(timespec="seconds")}',
            f'phase={phase or "-":<{self.phase_width}}',
            f'event={event:<{self.event_width}}',
            f'elapsed_s={_format_seconds(elapsed, self.elapsed_width)}',
            f'total_s={_format_seconds(total, self.total_width)}',
        ]
        if error is not None:
            fields.append(f'error={type(error).__name__}')
        self.output(' '.join(fields))
