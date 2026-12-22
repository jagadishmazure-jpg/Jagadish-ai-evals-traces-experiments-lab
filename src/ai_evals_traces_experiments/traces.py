"""Offline trace recorder simulating a trace observability platform.

A trace is one end-to-end request. Spans are its steps: crew, agent, task,
prompt, tool, data, report. Each span carries input, output, status, cost
and latency so a trace list, summary and graph can be built from them.
All data is fictional and simulated; nothing calls a network or a model.
"""
from __future__ import annotations

from dataclasses import dataclass, field

SPAN_KINDS = {"crew", "agent", "task", "prompt", "tool", "data", "report"}


@dataclass
class Span:
    name: str
    kind: str
    parent: str | None = None
    input_text: str = ""
    output_text: str = ""
    status: str = "success"
    cost_usd: float = 0.0
    latency_ms: float = 0.0

    def validate(self) -> None:
        if self.kind not in SPAN_KINDS:
            raise ValueError(f"unknown span kind: {self.kind}")
        if self.status not in {"success", "failed"}:
            raise ValueError(f"unknown span status: {self.status}")
        if self.cost_usd < 0 or self.latency_ms < 0:
            raise ValueError("cost and latency must be non-negative")


@dataclass
class Trace:
    trace_id: str
    input_text: str
    output_text: str = ""
    spans: list[Span] = field(default_factory=list)

    @property
    def status(self) -> str:
        return "failed" if any(s.status == "failed" for s in self.spans) else "success"

    @property
    def total_cost_usd(self) -> float:
        return round(sum(s.cost_usd for s in self.spans), 6)

    @property
    def total_latency_ms(self) -> float:
        return round(sum(s.latency_ms for s in self.spans), 3)

    def graph_edges(self) -> list[tuple[str, str]]:
        """Parent -> child edges of the trace graph."""
        return [(s.parent, s.name) for s in self.spans if s.parent]


class TraceRecorder:
    """Register a project once, then record auto-instrumented traces."""

    def __init__(self, project_name: str):
        if not project_name.strip():
            raise ValueError("project_name is required to register")
        self.project_name = project_name
        self.auto_instrumented = True
        self._traces: list[Trace] = []

    def record(self, trace: Trace) -> Trace:
        if not trace.input_text.strip():
            raise ValueError("a trace needs an input")
        names = {s.name for s in trace.spans}
        for span in trace.spans:
            span.validate()
            if span.parent and span.parent not in names:
                raise ValueError(f"span parent not in trace: {span.parent}")
        if any(t.trace_id == trace.trace_id for t in self._traces):
            raise ValueError(f"duplicate trace_id: {trace.trace_id}")
        self._traces.append(trace)
        return trace

    @property
    def traces(self) -> list[Trace]:
        return list(self._traces)

    def summary(self) -> dict:
        if not self._traces:
            return {"trace_count": 0, "total_cost_usd": 0.0,
                    "total_latency_ms": 0.0, "success_rate": 0.0}
        successes = sum(1 for t in self._traces if t.status == "success")
        return {
            "trace_count": len(self._traces),
            "total_cost_usd": round(sum(t.total_cost_usd for t in self._traces), 6),
            "total_latency_ms": round(sum(t.total_latency_ms for t in self._traces), 3),
            "success_rate": round(successes / len(self._traces), 4),
        }

    def trace_list(self) -> list[dict]:
        return [{
            "trace_id": t.trace_id, "status": t.status,
            "input": t.input_text, "output": t.output_text,
            "cost_usd": t.total_cost_usd, "latency_ms": t.total_latency_ms,
        } for t in self._traces]


def build_financial_report_trace(trace_id: str, query: str, report_text: str,
                                 failed: bool = False) -> Trace:
    """Simulated crew trace: researcher + writer sub-agents, generic tools."""
    spans = [
        Span("crew", "crew", None, query, "crew started", cost_usd=0.001, latency_ms=40),
        Span("researcher", "agent", "crew", "role=researcher goal=gather financial data",
             "notes collected", cost_usd=0.012, latency_ms=900),
        Span("research-task", "task", "researcher",
             "delegation=allowed max_iterations=5", "task complete",
             cost_usd=0.002, latency_ms=120),
        Span("research-prompt", "prompt", "research-task", query, "prompt sent",
             cost_usd=0.008, latency_ms=600),
        Span("web-search-tool", "tool", "research-prompt", "search query",
             "search results", cost_usd=0.003, latency_ms=450),
        Span("financial-data", "data", "web-search-tool", "prices and ratios",
             "data rows", cost_usd=0.001, latency_ms=80),
        Span("writer", "agent", "crew", "role=writer goal=write the report",
             "draft written", cost_usd=0.010, latency_ms=750),
        Span("final-report", "report", "writer", "draft", report_text,
             status="failed" if failed else "success",
             cost_usd=0.001, latency_ms=60),
    ]
    return Trace(trace_id=trace_id, input_text=query,
                 output_text=report_text, spans=spans)
