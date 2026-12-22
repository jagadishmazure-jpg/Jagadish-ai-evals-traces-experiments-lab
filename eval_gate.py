"""Gate: traces record and summarise, the judge is binary with reasons,
the failure dataset holds failures only, and v2 improves under the
same judge. Malformed inputs must be rejected (bypass cases)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from ai_evals_traces_experiments import (  # noqa: E402
    CASES, Report, TraceRecorder, agent_v1, agent_v2, build_failure_dataset,
    build_financial_report_trace, judge_completeness, run_experiment,
)


def expect_reject(label, fn):
    try:
        fn()
    except ValueError:
        print(f"PASS reject: {label}")
        return True
    print(f"FAIL reject: {label} was accepted")
    return False


def main() -> int:
    ok = True
    recorder = TraceRecorder("financial-report-crew")
    for case in CASES:
        recorder.record(build_financial_report_trace(
            f"trace-{case.case_id}", case.query, agent_v1(case).text))
    summary = recorder.summary()
    if summary["trace_count"] == 12 and summary["total_cost_usd"] > 0:
        print(f"PASS traces recorded: {summary['trace_count']}, "
              f"cost ${summary['total_cost_usd']:.4f}, "
              f"latency {summary['total_latency_ms']:.0f} ms")
    else:
        print(f"FAIL trace summary: {summary}"); ok = False

    run1 = run_experiment(CASES, agent_v1)
    if run1["completeness"] == 0.5 and run1["passed"] == 6:
        print("PASS v1 completeness 0.50 (6/12)")
    else:
        print(f"FAIL v1 completeness {run1['completeness']}"); ok = False

    failures = build_failure_dataset(run1["results"])
    if len(failures) == 6:
        print("PASS failure-only dataset has 6 cases")
    else:
        print(f"FAIL failure dataset has {len(failures)} cases"); ok = False

    run2 = run_experiment(failures, agent_v2)
    if run2["completeness"] == 0.5:
        print("PASS v2 on failures 0.50 - half of previous failures now pass")
    else:
        print(f"FAIL v2 on failures {run2['completeness']}"); ok = False

    shallow = Report(["NHRT"], ["growth"], ["pe_ratio"], False, 90,
                     ["overview"])
    ann = judge_completeness(["NHRT"], "growth", shallow)
    if ann.score == 0.0 and ann.label == "incomplete" and ann.explanation:
        print("PASS judge is binary with an explanation")
    else:
        print("FAIL judge verdict"); ok = False

    ok &= expect_reject("empty project name", lambda: TraceRecorder(""))
    ok &= expect_reject("judge with no entities",
                        lambda: judge_completeness([], "growth", shallow))
    ok &= expect_reject("judge with no report",
                        lambda: judge_completeness(["NHRT"], "growth", None))
    ok &= expect_reject("empty experiment", lambda: run_experiment([], agent_v1))

    print("GATE PASS" if ok else "GATE FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
