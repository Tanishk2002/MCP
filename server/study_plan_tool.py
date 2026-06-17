"""Study plan generation logic."""
from dataclasses import dataclass, field
from typing import Any


@dataclass
class StudyPlanResult:
    schedule: list[dict[str, Any]]
    priority_order: list[str]
    recommendations: list[str]
    summary: str


def generate_study_plan(
    subjects: list[str],
    available_days: int,
    daily_hours: float,
    weak_subjects: list[str] | None = None,
) -> StudyPlanResult:
    if not subjects:
        raise ValueError("subjects list cannot be empty")
    if available_days <= 0:
        raise ValueError("available_days must be positive")
    if not (0.5 <= daily_hours <= 16):
        raise ValueError("daily_hours must be between 0.5 and 16")

    weak_subjects = weak_subjects or []
    invalid_weak = [s for s in weak_subjects if s not in subjects]
    if invalid_weak:
        raise ValueError(f"weak_subjects {invalid_weak} not found in subjects list")

    # Assign weights: weak subjects get 1.5x, others 1x
    weights = {s: 1.5 if s in weak_subjects else 1.0 for s in subjects}
    total_weight = sum(weights.values())
    total_hours = available_days * daily_hours

    # Hours per subject proportional to weight
    subject_hours = {s: round((w / total_weight) * total_hours, 1) for s, w in weights.items()}

    # Priority order: weak subjects first
    priority_order = sorted(subjects, key=lambda s: -weights[s])

    # Build day-wise schedule (round-robin across subjects by priority)
    schedule: list[dict[str, Any]] = []
    subject_remaining = dict(subject_hours)

    for day in range(1, available_days + 1):
        day_plan: list[dict[str, Any]] = []
        hours_left = daily_hours
        for subject in priority_order:
            if hours_left <= 0 or subject_remaining.get(subject, 0) <= 0:
                continue
            alloc = min(round(min(hours_left, subject_remaining[subject]), 1), daily_hours)
            if alloc > 0:
                day_plan.append({"subject": subject, "hours": alloc})
                subject_remaining[subject] = round(subject_remaining[subject] - alloc, 1)
                hours_left = round(hours_left - alloc, 1)
        schedule.append({"day": day, "sessions": day_plan})

    recommendations = [
        f"Prioritize {', '.join(weak_subjects)} — marked as weak areas." if weak_subjects else
        "All subjects weighted equally — adjust weak subjects for better focus.",
        "Take a 10-minute break every 45-50 minutes of study.",
        "Reserve last day for quick revision of all topics.",
        f"Allocate {subject_hours} hours per subject across {available_days} days.",
    ]

    summary = (
        f"Generated a {available_days}-day plan with {daily_hours}h/day "
        f"covering {len(subjects)} subjects ({total_hours}h total)."
    )

    return StudyPlanResult(
        schedule=schedule,
        priority_order=priority_order,
        recommendations=recommendations,
        summary=summary,
    )
