"""AI evals traces and experiments lab (offline, simulated, fictional)."""
from .experiments import CASES, agent_v1, agent_v2, build_failure_dataset, run_experiment
from .judge import Annotation, Report, judge_completeness
from .traces import Span, Trace, TraceRecorder, build_financial_report_trace

__all__ = [
    "CASES", "Annotation", "Report", "Span", "Trace", "TraceRecorder",
    "agent_v1", "agent_v2", "build_failure_dataset",
    "build_financial_report_trace", "judge_completeness", "run_experiment",
]
