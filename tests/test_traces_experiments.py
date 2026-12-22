import pytest

from ai_evals_traces_experiments import (
    CASES, Report, Span, Trace, TraceRecorder, agent_v1, agent_v2,
    build_failure_dataset, build_financial_report_trace, judge_completeness,
    run_experiment,
)


def good_report(**kw):
    base = dict(
        entities_covered=["NHRT", "BPKF"], focus_topics=["growth"],
        ratios=["pe_ratio", "roe"], has_current_price=True, news_age_days=5,
        sections=["overview", "data", "analysis", "outlook"],
        comparison_statement="NHRT is stronger than BPKF on growth.",
    )
    base.update(kw)
    return Report(**base)


# --- traces ---
def test_recorder_summary_counts_cost_latency():
    rec = TraceRecorder("financial-report-crew")
    rec.record(build_financial_report_trace("t1", "q1", "report one"))
    rec.record(build_financial_report_trace("t2", "q2", "report two", failed=True))
    summary = rec.summary()
    assert summary["trace_count"] == 2
    assert summary["total_cost_usd"] > 0
    assert summary["total_latency_ms"] > 0
    assert summary["success_rate"] == 0.5


def test_trace_list_has_input_output_status():
    rec = TraceRecorder("p")
    rec.record(build_financial_report_trace("t1", "my query", "my report"))
    row = rec.trace_list()[0]
    assert row["input"] == "my query" and row["output"] == "my report"
    assert row["status"] == "success"


def test_trace_graph_edges_follow_crew_to_report():
    trace = build_financial_report_trace("t1", "q", "r")
    edges = trace.graph_edges()
    assert ("crew", "researcher") in edges
    assert ("researcher", "research-task") in edges
    assert ("writer", "final-report") in edges


def test_recorder_rejects_empty_project():
    with pytest.raises(ValueError):
        TraceRecorder("  ")


def test_recorder_rejects_duplicate_trace_id():
    rec = TraceRecorder("p")
    rec.record(build_financial_report_trace("t1", "q", "r"))
    with pytest.raises(ValueError):
        rec.record(build_financial_report_trace("t1", "q", "r"))


def test_recorder_rejects_unknown_parent_and_kind():
    rec = TraceRecorder("p")
    bad = Trace("t9", "q", "r", [Span("x", "agent", parent="ghost")])
    with pytest.raises(ValueError):
        rec.record(bad)
    bad2 = Trace("t10", "q", "r", [Span("x", "mystery")])
    with pytest.raises(ValueError):
        rec.record(bad2)


def test_empty_recorder_summary_is_zero():
    assert TraceRecorder("p").summary()["trace_count"] == 0


# --- judge ---
def test_complete_report_scores_one():
    ann = judge_completeness(["NHRT", "BPKF"], "growth", good_report())
    assert ann.label == "complete" and ann.score == 1.0


def test_missing_entity_is_incomplete():
    ann = judge_completeness(["NHRT", "BPKF"], "growth",
                             good_report(entities_covered=["NHRT"]))
    assert ann.score == 0.0 and "missing entities" in ann.explanation


def test_focus_not_addressed_is_incomplete():
    ann = judge_completeness(["NHRT"], "risk",
                             good_report(entities_covered=["NHRT"],
                                         comparison_statement=None))
    assert ann.score == 0.0 and ann.checks["focus_addressed"] is False


def test_one_ratio_only_is_incomplete():
    ann = judge_completeness(["NHRT", "BPKF"], "growth",
                             good_report(ratios=["pe_ratio"]))
    assert ann.score == 0.0 and "more than one" in ann.explanation


def test_stale_news_and_no_price_are_incomplete():
    ann = judge_completeness(["NHRT", "BPKF"], "growth",
                             good_report(news_age_days=90, has_current_price=False))
    assert ann.score == 0.0
    assert "current price" in ann.explanation
    assert "recent window" in ann.explanation


def test_shallow_report_is_incomplete():
    ann = judge_completeness(["NHRT", "BPKF"], "growth",
                             good_report(sections=["overview"]))
    assert ann.score == 0.0 and ann.checks["depth"] is False


def test_comparison_without_verdict_statement_fails():
    ann = judge_completeness(["NHRT", "BPKF"], "growth",
                             good_report(comparison_statement="Both are shown."))
    assert ann.score == 0.0
    assert "which entity is stronger" in ann.explanation


def test_single_entity_needs_no_comparison():
    ann = judge_completeness(["NHRT"], "growth",
                             good_report(entities_covered=["NHRT"],
                                         comparison_statement=None))
    assert ann.score == 1.0


def test_judge_rejects_empty_entities_and_missing_report():
    with pytest.raises(ValueError):
        judge_completeness([], "growth", good_report())
    with pytest.raises(ValueError):
        judge_completeness(["NHRT"], "growth", None)


# --- experiments ---
def test_v1_is_half_complete_with_six_failures():
    run = run_experiment(CASES, agent_v1)
    assert run["total"] == 12 and run["passed"] == 6
    assert run["completeness"] == 0.5


def test_failure_dataset_contains_only_failures():
    run = run_experiment(CASES, agent_v1)
    failures = build_failure_dataset(run["results"])
    assert len(failures) == 6
    assert all(c.case_id in {"c03", "c05", "c07", "c09", "c10", "c11"}
               for c in failures)


def test_v2_on_failure_dataset_scores_half():
    failures = build_failure_dataset(run_experiment(CASES, agent_v1)["results"])
    rerun = run_experiment(failures, agent_v2)
    assert rerun["completeness"] == 0.5
    assert rerun["passed"] == 3


def test_v2_beats_v1_on_full_set_with_same_judge():
    assert (run_experiment(CASES, agent_v2)["completeness"]
            > run_experiment(CASES, agent_v1)["completeness"])


def test_per_example_results_inspectable():
    rerun = run_experiment(
        build_failure_dataset(run_experiment(CASES, agent_v1)["results"]),
        agent_v2)
    labels = {r.case.case_id: r.annotation.label for r in rerun["results"]}
    assert labels["c03"] == "complete"
    assert labels["c07"] == "incomplete"


def test_empty_experiment_rejected():
    with pytest.raises(ValueError):
        run_experiment([], agent_v1)


def test_cases_include_multi_entity_comparisons():
    assert any(len(c.entities) > 1 for c in CASES)
    assert len({c.focus for c in CASES}) >= 3
