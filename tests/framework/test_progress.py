from datetime import datetime, timedelta

import pytest

from vir.framework.progress import ProgressReporter


def test_progress_reporter_reports_aligned_start_done_and_timings():
    clock_values = iter([10.0, 11.0, 13.5, 14.0])
    wall_times = [datetime(2026, 9, 6, 23, 59, 59) + timedelta(seconds=i) for i in range(4)]
    wall_clock_values = iter(wall_times)
    timestamps = [value.astimezone().isoformat(timespec='seconds') for value in wall_times]
    output: list[str] = []
    progress = ProgressReporter(
        'example',
        output=output.append,
        clock=lambda: next(clock_values),
        wall_clock=lambda: next(wall_clock_values),
    )

    with progress.phase('work'):
        pass
    total = progress.finish()

    assert output == [
        f'[example]        time={timestamps[0]} phase=-                         event=start  elapsed_s=        - total_s=    0.000',
        f'[example]        time={timestamps[1]} phase=work                      event=start  elapsed_s=        - total_s=    1.000',
        f'[example]        time={timestamps[2]} phase=work                      event=done   elapsed_s=    2.500 total_s=    3.500',
        f'[example]        time={timestamps[3]} phase=-                         event=done   elapsed_s=        - total_s=    4.000',
    ]
    assert progress.timings == {'work': 2.5}
    assert total == 4.0


def test_progress_reporter_reports_failed_phase_and_reraises():
    clock_values = iter([10.0, 11.0, 12.0])
    wall_time = datetime(2026, 9, 6, 12, 34, 56)
    timestamp = wall_time.astimezone().isoformat(timespec='seconds')
    output: list[str] = []
    progress = ProgressReporter(
        'example', output=output.append, clock=lambda: next(clock_values), wall_clock=lambda: wall_time
    )

    with pytest.raises(ValueError, match='broken'), progress.phase('work'):
        raise ValueError('broken')

    assert output[-2:] == [
        f'[example]        time={timestamp} phase=work                      event=failed elapsed_s=    1.000 total_s=    2.000 error=ValueError',
        f'[example]        time={timestamp} phase=-                         event=failed elapsed_s=        - total_s=    2.000 error=ValueError',
    ]
    assert progress.timings == {'work': 1.0}


def test_progress_reporter_accepts_custom_column_widths():
    clock_values = iter([10.0, 11.0])
    wall_time = datetime(2026, 9, 6, 12, 34, 56)
    timestamp = wall_time.astimezone().isoformat(timespec='seconds')
    output: list[str] = []
    progress = ProgressReporter(
        'example',
        output=output.append,
        clock=lambda: next(clock_values),
        wall_clock=lambda: wall_time,
        reporter_width=0,
        phase_width=0,
        event_width=0,
        elapsed_width=0,
        total_width=0,
    )

    _ = progress.finish()

    assert output == [
        f'[example] time={timestamp} phase=- event=start elapsed_s=- total_s=0.000',
        f'[example] time={timestamp} phase=- event=done elapsed_s=- total_s=1.000',
    ]


def test_progress_reporter_rejects_invalid_column_widths():
    with pytest.raises(AssertionError, match='column widths must be nonnegative integers'):
        _ = ProgressReporter('example', phase_width=-1)
