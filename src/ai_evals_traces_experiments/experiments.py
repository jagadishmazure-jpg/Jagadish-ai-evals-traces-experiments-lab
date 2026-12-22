"""Failure-driven experiments with a simulated financial-report crew.

Twelve fictional queries vary by company and focus area, including
multi-entity comparisons. Agent v1 has weak instructions; agent v2 adds
the improved instructions (more than one ratio, recent news window,
current prices, explicit comparison). The same judge scores both, so the
comparison is true. Everything is offline and deterministic.
"""
from __future__ import annotations

from dataclasses import dataclass

from .judge import Annotation, Report, judge_completeness


@dataclass(frozen=True)
class Case:
    case_id: str
    query: str
    entities: tuple[str, ...]
    focus: str
    hard_depth: bool = False   # needs deep sections v2 still cannot reach


CASES: list[Case] = [
    Case("c01", "Report on NorthHarvest Retail (NHRT) growth", ("NHRT",), "growth"),
    Case("c02", "Report on BluePeak Foods (BPKF) profitability", ("BPKF",), "profitability"),
    Case("c03", "Compare NHRT and BPKF on growth", ("NHRT", "BPKF"), "growth"),
    Case("c04", "Report on CedarLane Logistics (CDLN) risk", ("CDLN",), "risk"),
    Case("c05", "Compare BPKF and CDLN on profitability", ("BPKF", "CDLN"), "profitability"),
    Case("c06", "Report on HarborMint Energy (HRMT) growth", ("HRMT",), "growth"),
    Case("c07", "Compare NHRT, BPKF and HRMT on risk", ("NHRT", "BPKF", "HRMT"), "risk", hard_depth=True),
    Case("c08", "Report on SilverPine Health (SVPH) profitability", ("SVPH",), "profitability"),
    Case("c09", "Compare CDLN and HRMT on growth", ("CDLN", "HRMT"), "growth", hard_depth=True),
    Case("c10", "Report on GoldenField Farms (GDFM) risk", ("GDFM",), "risk", hard_depth=True),
    Case("c11", "Compare SVPH and GDFM on profitability", ("SVPH", "GDFM"), "profitability"),
    Case("c12", "Report on NorthHarvest Retail (NHRT) risk", ("NHRT",), "risk"),
]


def agent_v1(case: Case) -> Report:
    """Weak instructions: one ratio, stale news, no price, no verdict."""
    multi = len(case.entities) > 1
    weak = multi or case.hard_depth
    return Report(
        entities_covered=list(case.entities),
        focus_topics=[case.focus],
        ratios=["pe_ratio"] if weak else ["pe_ratio", "debt_to_equity"],
        has_current_price=not weak,
        news_age_days=90 if weak else 7,
        sections=["overview", "data"] if case.hard_depth else
                 ["overview", "data", "analysis", "outlook"],
        comparison_statement=None,
        text=f"Simulated v1 report for {case.query}.",
    )


def agent_v2(case: Case) -> Report:
    """Improved instructions; deep cases still fall short on sections."""
    multi = len(case.entities) > 1
    return Report(
        entities_covered=list(case.entities),
        focus_topics=[case.focus],
        ratios=["pe_ratio", "debt_to_equity", "roe"],
        has_current_price=True,
        news_age_days=5,
        sections=["overview", "data", "analysis"] if case.hard_depth else
                 ["overview", "data", "analysis", "outlook", "risks"],
        comparison_statement=(
            f"{case.entities[0]} is stronger than {case.entities[1]} on {case.focus}."
            if multi else None),
        text=f"Simulated v2 report for {case.query}.",
    )


@dataclass
class Result:
    case: Case
    annotation: Annotation


def run_experiment(cases: list[Case], agent, judge=judge_completeness) -> dict:
    """Run *agent* over *cases* and score every output with *judge*."""
    if not cases:
        raise ValueError("an experiment needs at least one case")
    results = [Result(c, judge(list(c.entities), c.focus, agent(c))) for c in cases]
    score = round(sum(r.annotation.score for r in results) / len(results), 4)
    return {"results": results, "completeness": score,
            "passed": sum(1 for r in results if r.annotation.score == 1.0),
            "total": len(results)}


def build_failure_dataset(results: list[Result]) -> list[Case]:
    """Dataset from failures only: the cases the judge marked incomplete."""
    return [r.case for r in results if r.annotation.score == 0.0]
