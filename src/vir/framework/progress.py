import sys
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import datetime
from time import perf_counter

_REPORTER_WIDTH = 16
_PHASE_WIDTH = 20
_EVENT_WIDTH = 6
_ELAPSED_WIDTH = 9
_TOTAL_WIDTH = 9


def _print_progress(message):
    stream = sys.stderr
    print(message, file=stream, flush=True)
    # ipykernel can queue the actual send behind the first flush's completion event.
    # A second flush waits behind that send before returning to the caller.
    stream.flush()


def _is_snake_case_identifier(value):
    return isinstance(value, str) and value.isidentifier() and value == value.lower()


def _format_seconds(value, width):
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
        name,
        *,
        output: Callable[[str], None] = _print_progress,
        clock=perf_counter,
        wall_clock=datetime.now,
        reporter_width=_REPORTER_WIDTH,
        phase_width=_PHASE_WIDTH,
        event_width=_EVENT_WIDTH,
        elapsed_width=_ELAPSED_WIDTH,
        total_width=_TOTAL_WIDTH,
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
        self.name = name
        self.output = output
        self.clock = clock
        self.wall_clock = wall_clock
        self.reporter_width = reporter_width
        self.phase_width = phase_width
        self.event_width = event_width
        self.elapsed_width = elapsed_width
        self.total_width = total_width
        self.timings = {}
        self._started_at = self.clock()
        self._finished = False
        self._report(event='start', total=0.0)

    @contextmanager
    def phase(self, name: str) -> Generator[None, None, None]:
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

    def finish(self):
        assert not self._finished, 'Progress reporter has already finished'
        self._finished = True
        total = self.clock() - self._started_at
        self._report(event='done', total=total)
        return total

    def _report(self, *, event, total, phase=None, elapsed=None, error=None):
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
