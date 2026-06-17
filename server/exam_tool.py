"""Exam countdown and milestone logic."""
from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class ExamCountdownResult:
    days_remaining: int
    exam_date: str
    weekly_milestones: list[dict[str, str]]
    suggestions: list[str]
    urgency: str


def _parse_date(exam_date: str) -> date:
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(exam_date, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date '{exam_date}'. Use YYYY-MM-DD or DD-MM-YYYY format.")


def calculate_exam_countdown(exam_date: str) -> ExamCountdownResult:
    today = date.today()
    target = _parse_date(exam_date)

    if target <= today:
        raise ValueError(f"Exam date {exam_date} must be in the future (today is {today})")

    days_remaining = (target - today).days
    weeks = days_remaining // 7
    leftover_days = days_remaining % 7

    # Build weekly milestones
    milestones: list[dict[str, str]] = []
    if days_remaining <= 7:
        milestones.append({"week": "This week", "focus": "Intensive revision, solve past papers"})
    else:
        total_weeks = weeks + (1 if leftover_days else 0)
        phases = {
            1: "Complete syllabus overview and identify weak areas",
            2: "Deep-dive into weak topics",
            3: "Practice problems and mock tests",
        }
        for w in range(1, total_weeks + 1):
            focus = phases.get(w, "Revision, mock tests, and self-assessment")
            if w == total_weeks:
                focus = "Final revision and rest before exam"
            milestones.append({"week": f"Week {w}", "focus": focus})

    # Urgency classification
    if days_remaining <= 3:
        urgency = "Critical"
    elif days_remaining <= 7:
        urgency = "High"
    elif days_remaining <= 14:
        urgency = "Medium"
    else:
        urgency = "Low"

    suggestions = [
        f"You have {days_remaining} days ({weeks}w {leftover_days}d) until your exam on {target}.",
        "Start with the most challenging topics while your mind is fresh.",
        "Use spaced repetition for better retention.",
        "Attempt at least 2 full mock tests in the final week.",
    ]
    if urgency in ("Critical", "High"):
        suggestions.append("⚠️ Limited time — focus only on high-weightage topics.")

    return ExamCountdownResult(
        days_remaining=days_remaining,
        exam_date=str(target),
        weekly_milestones=milestones,
        suggestions=suggestions,
        urgency=urgency,
    )
