"""Audit completed full-size workers and write timings, variability, memory, and coverage tables."""

import argparse
import gzip
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

from make_full_resolution_adaptive_plan import candidates
from run_full_resolution import completed_records

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[2]


def censor_description(entry):
    if entry['status'] == 'deadline':
        return f'study deadline during {entry["phase"]}'
    return f'{entry["status"]} at {entry["limit"]}s'


def robustness(rows, inputs, core_ids):
    """Compare candidate tails on shared workloads, retaining unresolved timeouts."""
    workloads = {}
    for row in rows:
        case = row['case']
        if case['g'] != 'f' or case['x'] != 0:
            continue
        # Different order names that generate identical inputs count as one workload.
        input_key = next(iter(inputs.get(case['id'], ())), ('unprepared', case['id']))
        key = (case['a'], case['nra'], case['q'], input_key)
        sample = workloads.setdefault(key, dict(case=case, aliases=set(), variants=defaultdict(list), core=False))
        sample['aliases'].add(case['id'])
        sample['core'] |= case['id'] in core_ids
        sample['variants'][row['variant']].append(row)
    groups, hardest, regressions, unresolved = defaultdict(list), [], [], []
    for sample in workloads.values():
        variants = {}
        for name, observations in sample['variants'].items():
            values = [value for row in observations for value in row['seconds']]
            variants[name] = dict(
                seconds=statistics.median(values) if values else None,
                observations=len(values),
                censored=[value for row in observations for value in row['censored']],
                raw=[path for row in observations for path in row['raw']],
            )
        sample['variants'] = variants
        case = sample['case']
        group = f'a{case["a"]}_{case["nra"]}_q{case["q"]}'
        groups[group].append(sample)
        good = {name: value for name, value in variants.items() if value['seconds'] is not None}
        best_name = min(good, key=lambda name: good[name]['seconds']) if good else None
        best = good[best_name]['seconds'] if good else None
        common = dict(group=group, case_id=case['id'], aliases=sorted(sample['aliases']))
        if good:
            hardest.append(
                common | dict(fastest_completed_index=best_name, seconds=best, raw=good[best_name]['raw'][0])
            )
        for name, value in variants.items():
            if value['seconds'] is None:
                unresolved.append(common | dict(variant=name, censored=value['censored'], raw=value['raw']))
            else:
                regressions.append(
                    common
                    | dict(
                        variant=name,
                        seconds=value['seconds'],
                        slowdown=value['seconds'] / best,
                        observations=value['observations'],
                        fastest_completed_index=best_name,
                        raw=value['raw'][0],
                    )
                )
    comparisons = []
    for group_name, samples in sorted(groups.items()):
        primary = candidates(samples[0]['case'], 'diversity')
        for cohort in ('core', 'all_main'):
            matched = [
                sample
                for sample in samples
                if (cohort != 'core' or sample['core']) and all(name in sample['variants'] for name in primary)
            ]
            if not matched:
                continue
            stats = {}
            for name in primary:
                completed = [sample for sample in matched if sample['variants'][name]['seconds'] is not None]
                seconds = [sample['variants'][name]['seconds'] for sample in completed]
                ratios = [
                    sample['variants'][name]['seconds']
                    / min(
                        sample['variants'][other]['seconds']
                        for other in primary
                        if sample['variants'][other]['seconds'] is not None
                    )
                    for sample in completed
                ]
                worst = max(completed, key=lambda sample: sample['variants'][name]['seconds']) if completed else None
                stats[name] = dict(
                    completed_workloads=len(completed),
                    attempted_workloads=len(matched),
                    unresolved_workloads=len(matched) - len(completed),
                    median_seconds=statistics.median(seconds) if seconds else None,
                    p95_seconds=statistics.quantiles(seconds, n=100, method='inclusive')[94]
                    if len(seconds) > 1
                    else seconds[0]
                    if seconds
                    else None,
                    maximum_seconds=max(seconds) if seconds else None,
                    maximum_slowdown=max(ratios) if ratios else None,
                    slowest_case=worst['case']['id'] if worst else None,
                    historical_censored_attempts=sum(len(sample['variants'][name]['censored']) for sample in matched),
                )
            comparisons.append(
                dict(group=group_name, cohort=cohort, candidate_indexes=primary, workloads=len(matched), stats=stats)
            )
    return dict(
        comparisons=comparisons,
        slowest_workloads=sorted(hardest, key=lambda row: row['seconds'], reverse=True),
        regressions=sorted(regressions, key=lambda row: row['slowdown'], reverse=True),
        unresolved=unresolved,
    )


def write_robustness(summary):
    data = summary['robustness']
    text = [
        '# Full-resolution worst-case observations',
        '',
        '[Study and scope](full_resolution.md). [All timings and raw evidence](full_resolution_timing_tables.md).',
        '',
        f'Generated at {summary["generated_at"]}. These are observed tails in a deliberately challenging sample, not a guarantee for arbitrary permutations or an estimate of their frequency in normal use.',
        '',
        'The shared-workload tables compare the competitive candidates on exactly the same attempted inputs. Input aliases count once. Core covers the six anchor orders per configuration; all_main includes those anchors and completed comparisons from the broader four-neighbor, seed-zero cohort. Other seeds and eight-neighbor controls remain in the full timing tables.',
        '',
        'Median, interpolated 95th percentile, maximum, and slowdown use completed measurements only. A candidate with unresolved timeouts has an unknown tail beyond its completed measurements and cannot be ranked as robust from those statistics. A later completed follow-up resolves the missing runtime but retains the earlier timeout in the evidence. Slowdown compares each candidate with the fastest completed candidate on that same input.',
        '',
        'Each workload contributes the median of its independent completed process runs. Repeat ranges are in the full timing tables. The small core cohort makes its percentile close to its maximum; neither is a population estimate.',
        '',
    ]
    for comparison in data['comparisons']:
        text += [
            f'## {comparison["group"]}: {comparison["cohort"]}',
            '',
            f'{comparison["workloads"]} shared workloads; every listed index was attempted on each.',
            '',
            '| Index | Completed | Median s | P95 s | Maximum s | Maximum slowdown | Unresolved workloads |',
            '| --- | ---: | ---: | ---: | ---: | ---: | ---: |',
        ]
        for name, value in comparison['stats'].items():
            fields = [
                '—' if value[key] is None else f'{value[key]:.2f}'
                for key in ('median_seconds', 'p95_seconds', 'maximum_seconds', 'maximum_slowdown')
            ]
            text.append(
                f'| {name} | {value["completed_workloads"]}/{value["attempted_workloads"]} | {" | ".join(fields)} | {value["unresolved_workloads"]} |'
            )
        text.append('')
    text += [
        '## Slowest workloads with the fastest completed candidate',
        '',
        'The three slowest distinct inputs per algorithm/representative/colorspace configuration are shown. The candidate set varies outside the core; this does not establish the fastest possible implementation.',
        '',
        '| Configuration | Case | Fastest completed index | Seconds | Evidence |',
        '| --- | --- | --- | ---: | --- |',
    ]
    counts = Counter()
    for row in data['slowest_workloads']:
        if counts[row['group']] >= 3:
            continue
        counts[row['group']] += 1
        text.append(
            f'| {row["group"]} | `{row["case_id"]}` | {row["fastest_completed_index"]} | {row["seconds"]:.2f} | [log]({row["raw"]}) |'
        )
    text += [
        '',
        '## Largest completed regressions',
        '',
        'The three largest measured slowdowns per configuration, including candidates outside the competitive shortlist. An unresolved timeout is not converted into a completed runtime or a slowdown ratio.',
        '',
        '| Configuration | Case | Index | Seconds | Slowdown | Runs | Faster index | Evidence |',
        '| --- | --- | --- | ---: | ---: | ---: | --- | --- |',
    ]
    counts = Counter()
    for row in data['regressions']:
        if counts[row['group']] >= 3:
            continue
        counts[row['group']] += 1
        text.append(
            f'| {row["group"]} | `{row["case_id"]}` | {row["variant"]} | {row["seconds"]:.2f} | {row["slowdown"]:.2f}x | {row["observations"]} | {row["fastest_completed_index"]} | [log]({row["raw"]}) |'
        )
    text += [
        '',
        '## Unresolved censored comparisons',
        '',
        'These cases have no completed runtime for the listed index. Limits apply to a worker phase, which also includes delivery and verification overhead.',
        '',
        '| Case | Index | Attempts | Evidence |',
        '| --- | --- | --- | --- |',
    ]
    for row in data['unresolved']:
        limits = ', '.join(censor_description(entry) for entry in row['censored'])
        links = ', '.join(f'[log {i + 1}]({path})' for i, path in enumerate(row['raw']))
        text.append(f'| `{row["case_id"]}` | {row["variant"]} | {limits} | {links} |')
    if not data['unresolved']:
        text += ['| No unresolved comparisons | — | — | — |']
    text.append('')
    (PROJECT / 'full_resolution_robustness.md').write_text('\n'.join(text))


def load(directory):
    status = json.loads((directory / 'status.json').read_text())
    plan_path = Path(status['plan'])
    assert hashlib.sha256(plan_path.read_bytes()).hexdigest() == status['plan_sha256']
    plan = json.loads(plan_path.read_text())
    manifest = plan_path.with_name(plan['cases_file'])
    assert hashlib.sha256(manifest.read_bytes()).hexdigest() == status['manifest_sha256']
    cases = {case['id']: case for case in json.loads(manifest.read_text())}
    records = []
    for record in completed_records(directory / 'runs.jsonl'):
        path = PROJECT / record['raw']
        with gzip.open(path, 'rt') as stream:
            events = [json.loads(line) for line in stream]
        case = cases[record['job']['case_id']]
        environment = next((event for event in events if event['event'] == 'environment'), None)
        measured_case = next((event['case'] for event in events if event['event'] == 'case_started'), None)
        record['environment'] = None
        if environment is not None:
            assert environment['manifest_sha256'] == status['manifest_sha256']
            for name, digest in environment['source_sha256'].items():
                assert plan['source_sha256'][name] == digest
            record['environment'] = {
                key: environment[key] for key in ('python', 'numpy', 'numba', 'machine', 'boundscheck')
            }
            record['checkout'] = environment['checkout']
        if measured_case is not None:
            assert measured_case['shape'] == [4096, 4096]
            for key in (
                'a',
                'nra',
                'q',
                'g',
                'x',
                'c',
                'cd',
                'cj',
                'shape',
                'order',
                'starts_count',
                'fcp',
                'pd',
                'index_int',
            ):
                assert measured_case[key] == case[key], (record['job']['id'], key)
        if record['status'] == 'completed':
            assert environment is not None and measured_case is not None
            prepared = next(event for event in events if event['event'] == 'prepared')
            growth = next(event for event in events if event['event'] == 'growth')
            assert growth['variant'] == record['job']['variant']
            assert prepared == record['prepared'] and growth == record['growth']
            assert all(growth[key] for key in ('complete_unique', 'same_paint', 'same_rng'))
        record['case'] = case
        records.append(record)
    return status, plan, cases, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='*', type=Path)
    args = parser.parse_args()
    directories = args.directories or sorted((PROJECT / 'results').glob('full_resolution_4096*'))
    all_cases, records, batches, core_ids = {}, [], [], set()
    for directory in directories:
        status, plan, cases, measured = load(directory)
        core_ids.update(plan['core_case_ids'])
        for key, case in cases.items():
            if key in all_cases:
                assert all_cases[key] == case
            all_cases[key] = case
        planned = {job['id']: job for job in plan['jobs']}
        repeat_path = directory / 'repeat_jobs.json'
        if repeat_path.exists():
            for job in json.loads(repeat_path.read_text()):
                assert job['id'] not in planned
                planned[job['id']] = job
        measured_ids = {record['job']['id'] for record in measured}
        assert measured_ids <= planned.keys()
        phase_coverage = {}
        for phase in plan.get('phase_order', sorted({job['phase'] for job in planned.values()})):
            ids = {key for key, job in planned.items() if job['phase'] == phase}
            observations = [record for record in measured if record['job']['id'] in ids]
            phase_coverage[phase] = dict(
                planned=len(ids),
                recorded=len(observations),
                completed=sum(record['status'] == 'completed' for record in observations),
                statuses=dict(Counter(record['status'] for record in observations)),
                unattempted=len(ids - measured_ids),
            )
        batches.append(
            dict(
                directory=str(directory.relative_to(PROJECT)),
                status=status,
                planned_jobs=len(plan['jobs']),
                total_jobs_including_selected_repeats=len(planned),
                unattempted_jobs=len(planned.keys() - measured_ids),
                phase_coverage=phase_coverage,
            )
        )
        records.extend(measured)
    grouped = defaultdict(list)
    inputs, all_inputs, outputs, starts = defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(set)
    for record in records:
        case = record['case']
        grouped[(case['id'], record['job']['variant'])].append(record)
        if record['prepared'] is not None:
            all_inputs[case['id']].add(
                tuple(record['prepared'][key] for key in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'))
            )
        if record['status'] != 'completed':
            continue
        prepared, growth = record['prepared'], record['growth']
        input_key = tuple(prepared[key] for key in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'))
        inputs[case['id']].add(input_key)
        outputs[case['id']].add((growth['paint_sha256'], growth['rng_sha256']))
        starts[(tuple(case['shape']), case['g'], case['x'])].add(prepared['starts_sha256'])
    assert all(len(values) == 1 for values in inputs.values())
    assert all(len(values) == 1 for values in all_inputs.values())
    assert all(len(values) == 1 for values in outputs.values())
    assert all(len(values) == 1 for values in starts.values())
    rows = []
    for (case_id, variant), observations in grouped.items():
        good = [record for record in observations if record['status'] == 'completed']
        times = [record['growth']['seconds'] for record in good]
        rows.append(
            dict(
                case=all_cases[case_id],
                variant=variant,
                observations=len(times),
                seconds=times,
                median_seconds=statistics.median(times) if times else None,
                min_seconds=min(times) if times else None,
                max_seconds=max(times) if times else None,
                max_process_rss_gib=max(record['peak_rss_bytes'] for record in observations) / 1024**3,
                preparation_seconds=[record['prepared']['seconds'] for record in good],
                censored=[
                    dict(
                        status=record['status'],
                        limit=None if record['status'] == 'deadline' else record['job']['growth_limit_seconds'],
                        phase=record['last_phase'],
                        phase_wall_seconds=record['phase_wall_seconds'],
                        worker_wall_seconds=record['wall_seconds'],
                    )
                    for record in observations
                    if record['status'] != 'completed'
                ],
                raw=[record['raw'] for record in observations],
            )
        )
    rows.sort(
        key=lambda row: (
            row['case']['a'],
            row['case']['nra'],
            row['case']['q'],
            row['case']['g'],
            row['case']['x'],
            row['case']['order']['id'],
            row['variant'],
        )
    )
    environments = Counter(
        json.dumps(record['environment'], sort_keys=True) for record in records if record['environment'] is not None
    )
    assert len(environments) == 1, 'Do not pool timings from different runtime environments.'
    summary = dict(
        generated_at=datetime.now(UTC).isoformat(),
        batches=batches,
        environments=[json.loads(value) | dict(workers=count) for value, count in environments.items()],
        checkouts=sorted({record['checkout'] for record in records if record.get('checkout')}),
        attempted_jobs=len(records),
        statuses=dict(Counter(record['status'] for record in records)),
        planned_cases=len(all_cases),
        measured_cases=len({record['case']['id'] for record in records}),
        unattempted_case_ids=sorted(all_cases.keys() - {record['case']['id'] for record in records}),
        completed_cases=len(inputs),
        exact_inputs_and_outputs_match=True,
        completed_cases_with_multiple_variants=sum(
            len(
                {
                    record['job']['variant']
                    for record in records
                    if record['case']['id'] == case_id and record['status'] == 'completed'
                }
            )
            > 1
            for case_id in inputs
        ),
        rows=rows,
        robustness=robustness(rows, all_inputs, core_ids),
    )
    (PROJECT / 'results/full_resolution_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    text = [
        '# Full-resolution timing tables',
        '',
        '[Study and interpretation](full_resolution.md). [Worst-case observations](full_resolution_robustness.md). All images contain 4096x4096 pixels and all 256^3 RGB colors, with 25 random starts.',
        '',
        f'Generated at {summary["generated_at"]}. {summary["attempted_jobs"]} jobs attempted across {summary["measured_cases"]} configurations; {summary["statuses"].get("completed", 0)} completed measurements. The queue contains {summary["planned_cases"]} configurations. Unattempted cases have no timing claim.',
        '',
        'Times include index construction and growth after JIT warmup. Preparation and verification are excluded. RSS is the peak of the whole worker, including preparation. Each repeat runs in a fresh process. A timeout describes a phase limit, not a completed growth time.',
        '',
        f'Exact input, paint, and RNG hashes agree within every measured configuration. {summary["completed_cases_with_multiple_variants"]} configurations currently have completed independent comparisons between indexes.',
        '',
    ]
    table_groups = defaultdict(list)
    for row in rows:
        case = row['case']
        table_groups[(case['a'], case['nra'], case['q'], case['g'], case['x'])].append(row)
    for (a, nra, q, g, seed), group in sorted(table_groups.items()):
        text += [
            f'## a={a}, nra={nra}, q={q}, g={g}, seed={seed}',
            '',
            '| Order | Index | Median seconds | Range | Runs | Peak GiB | Evidence |',
            '| --- | --- | ---: | --- | ---: | ---: | --- |',
        ]
        for row in group:
            seconds = f'{row["median_seconds"]:.3f}' if row['observations'] else '—'
            span = (
                f'{row["min_seconds"]:.3f}-{row["max_seconds"]:.3f}'
                if row['observations'] > 1
                else 'Single observation'
                if row['observations']
                else 'No completed observation'
            )
            if row['censored']:
                span += '; ' + ', '.join(censor_description(entry) for entry in row['censored'])
            links = ', '.join(f'[log {i + 1}]({path})' for i, path in enumerate(row['raw']))
            text.append(
                f'| `{row["case"]["order"]["id"]}` | {row["variant"]} | {seconds} | {span} | {row["observations"]} | {row["max_process_rss_gib"]:.3f} | {links} |'
            )
        text.append('')
    (PROJECT / 'full_resolution_timing_tables.md').write_text('\n'.join(text))
    write_robustness(summary)
    print(json.dumps({key: value for key, value in summary.items() if key not in ('rows', 'batches', 'robustness')}))


if __name__ == '__main__':
    main()
