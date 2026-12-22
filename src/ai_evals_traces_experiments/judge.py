"""Deterministic completeness judge (offline stand-in for a judge prompt).

The rubric mirrors a judge prompt with input/output variables:
- every requested ticker/entity is covered,
- the requested focus area is addressed,
- financial data requirements are met (more than one ratio, a current
  price, news inside a recent window),
- the report has depth (enough sections),
- if several entities were asked about, an explicit comparison says
  which is stronger / better.
Missing or failed items are counter-examples: the verdict is incomplete.
The score is binary: complete 1.0, incomplete 0.0, always with an
annotation explaining the verdict.
"""
from __future__ import annotations

from dataclasses import dataclass, field

MIN_RATIOS = 2
MAX_NEWS_AGE_DAYS = 30
MIN_SECTIONS = 4
COMPARISON_WORDS = ("stronger", "better", "outperforms", "weaker", "leads")


@dataclass
class Report:
    entities_covered: list[str]
    focus_topics: list[str]
    ratios: list[str]
    has_current_price: bool
    news_age_days: int
    sections: list[str]
    comparison_statement: str | None = None
    text: str = ""


@dataclass
class Annotation:
    label: str            # "complete" or "incomplete"
    score: float          # 1.0 or 0.0
    explanation: str
    checks: dict = field(default_factory=dict)


def judge_completeness(entities: list[str], focus: str, report: Report) -> Annotation:
    if not entities:
        raise ValueError("judge needs at least one requested entity")
    if report is None:
        raise ValueError("judge needs a report output to evaluate")

    checks: dict[str, bool] = {}
    reasons: list[str] = []

    missing = [e for e in entities if e not in report.entities_covered]
    checks["entity_coverage"] = not missing
    if missing:
        reasons.append(f"missing entities: {', '.join(missing)}")

    checks["focus_addressed"] = focus in report.focus_topics
    if not checks["focus_addressed"]:
        reasons.append(f"focus area not addressed: {focus}")

    checks["financial_data"] = (
        len(report.ratios) >= MIN_RATIOS
        and report.has_current_price
        and report.news_age_days <= MAX_NEWS_AGE_DAYS
    )
    if len(report.ratios) < MIN_RATIOS:
        reasons.append(f"only {len(report.ratios)} financial ratio(s), need more than one")
    if not report.has_current_price:
        reasons.append("no current price")
    if report.news_age_days > MAX_NEWS_AGE_DAYS:
        reasons.append(f"news is {report.news_age_days} days old, outside the recent window")

    checks["depth"] = len(report.sections) >= MIN_SECTIONS
    if not checks["depth"]:
        reasons.append(f"only {len(report.sections)} section(s), report lacks depth")

    if len(entities) > 1:
        stmt = (report.comparison_statement or "").lower()
        checks["comparison"] = bool(stmt) and any(w in stmt for w in COMPARISON_WORDS)
        if not checks["comparison"]:
            reasons.append(
                "comparison present in data but no explicit statement of "
                "which entity is stronger/better")
    else:
        checks["comparison"] = True

    complete = all(checks.values())
    return Annotation(
        label="complete" if complete else "incomplete",
        score=1.0 if complete else 0.0,
        explanation=("All rubric checks passed." if complete
                     else "Incomplete: " + "; ".join(reasons) + "."),
        checks=checks,
    )
