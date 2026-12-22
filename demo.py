"""Demo: record traces, judge completeness, run a failure-driven experiment.

Offline and simulated throughout: no live model, no network, fictional
companies. The deterministic judge stands in for a judge prompt.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from ai_evals_traces_experiments import (  # noqa: E402
    CASES, TraceRecorder, agent_v1, agent_v2, build_failure_dataset,
    build_financial_report_trace, run_experiment,
)


def main() -> int:
    recorder = TraceRecorder("financial-report-crew")
    for case in CASES:
        recorder.record(build_financial_report_trace(
            f"trace-{case.case_id}", case.query,
            agent_v1(case).text))
    summary = recorder.summary()
    print(f"Project: {recorder.project_name} (auto-instrumented, simulated)")
    print(f"Traces: {summary['trace_count']}, "
          f"total cost ${summary['total_cost_usd']:.4f}, "
          f"total latency {summary['total_latency_ms']:.0f} ms, "
          f"success rate {summary['success_rate']:.0%}")
    first = recorder.traces[0]
    print("Trace graph: " + " -> ".join(
        [first.spans[0].name] + [child for _, child in first.graph_edges()]))

    run1 = run_experiment(CASES, agent_v1)
    print(f"\nExperiment v1 completeness: {run1['completeness']:.2f} "
          f"({run1['passed']}/{run1['total']} complete) - room to grow")
    for result in run1["results"]:
        if result.annotation.score == 0.0:
            print(f"- {result.case.case_id} {result.annotation.explanation}")

    failures = build_failure_dataset(run1["results"])
    print(f"\nFailure-only dataset: {len(failures)} cases")
    run2 = run_experiment(failures, agent_v2)
    print(f"Experiment v2 on failures (same judge): "
          f"{run2['completeness']:.2f} ({run2['passed']}/{run2['total']} "
          f"of the previous failures now pass)")
    for result in run2["results"]:
        print(f"- {result.case.case_id}: {result.annotation.label} "
              f"({result.annotation.score:.1f})")
    full2 = run_experiment(CASES, agent_v2)
    print(f"\nExperiment v2 on the full set: {full2['completeness']:.2f} "
          f"({full2['passed']}/{full2['total']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
