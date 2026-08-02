import pytest

from tori.framework.progress import ProgressReporter


def test_progress_reporter_reports_aligned_start_done_and_timings():
    clock_values = iter([10.0, 11.0, 13.5, 14.0])
    output = []
    progress = ProgressReporter('example', output=output.append, clock=lambda: next(clock_values))

    with progress.phase('work'):
        pass
    total = progress.finish()

    assert output == [
        '[example]        phase=-                    event=start  elapsed_s=        - total_s=    0.000',
        '[example]        phase=work                 event=start  elapsed_s=        - total_s=    1.000',
        '[example]        phase=work                 event=done   elapsed_s=    2.500 total_s=    3.500',
        '[example]        phase=-                    event=done   elapsed_s=        - total_s=    4.000',
    ]
    assert progress.timings == {'work': 2.5}
    assert total == 4.0


def test_progress_reporter_reports_failed_phase_and_reraises():
    clock_values = iter([10.0, 11.0, 12.0])
    output = []
    progress = ProgressReporter('example', output=output.append, clock=lambda: next(clock_values))

    with pytest.raises(ValueError, match='broken'), progress.phase('work'):
        raise ValueError('broken')

    assert output[-2:] == [
        '[example]        phase=work                 event=failed elapsed_s=    1.000 total_s=    2.000 error=ValueError',
        '[example]        phase=-                    event=failed elapsed_s=        - total_s=    2.000 error=ValueError',
    ]
    assert progress.timings == {'work': 1.0}


def test_progress_reporter_accepts_custom_column_widths():
    clock_values = iter([10.0, 11.0])
    output = []
    progress = ProgressReporter(
        'example',
        output=output.append,
        clock=lambda: next(clock_values),
        reporter_width=0,
        phase_width=0,
        event_width=0,
        elapsed_width=0,
        total_width=0,
    )

    progress.finish()

    assert output == [
        '[example] phase=- event=start elapsed_s=- total_s=0.000',
        '[example] phase=- event=done elapsed_s=- total_s=1.000',
    ]


def test_progress_reporter_rejects_invalid_column_widths():
    with pytest.raises(AssertionError, match='column widths must be nonnegative integers'):
        ProgressReporter('example', phase_width=-1)
