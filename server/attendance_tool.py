"""Attendance calculation logic."""
from dataclasses import dataclass
import math


@dataclass
class AttendanceResult:
    current_percentage: float
    safe_to_skip: int
    classes_to_attend: int
    status: str
    explanation: str


def calculate_attendance(
    attended: int,
    total: int,
    required_percentage: float,
) -> AttendanceResult:
    if attended < 0:
        raise ValueError("attended cannot be negative")
    if total <= 0:
        raise ValueError("total must be positive")
    if attended > total:
        raise ValueError("attended cannot exceed total classes")
    if not (0.0 < required_percentage <= 100.0):
        raise ValueError("required_percentage must be between 0 and 100")

    current = round((attended / total) * 100, 2)
    required_fraction = required_percentage / 100

    # Classes you can skip while staying above threshold
    # (attended) / (total + x) >= required  =>  x <= (attended - required*total) / required
    safe_to_skip = max(0, math.floor((attended - required_fraction * total) / required_fraction))

    # Classes needed to reach threshold if below
    if current < required_percentage:
        # (attended + x) / (total + x) >= required  =>  x >= (required*total - attended) / (1 - required)
        if required_fraction >= 1.0:
            classes_to_attend = -1  # impossible
        else:
            classes_to_attend = math.ceil(
                (required_fraction * total - attended) / (1 - required_fraction)
            )
        status = "Below Required"
    else:
        classes_to_attend = 0
        status = "Above Required"

    explanation = (
        f"You attended {attended}/{total} classes — current attendance: {current}%. "
        f"Required: {required_percentage}%. Status: {status}. "
        + (
            f"You can safely skip {safe_to_skip} more classes."
            if status == "Above Required"
            else f"You need to attend {classes_to_attend} consecutive classes to reach {required_percentage}%."
        )
    )
    return AttendanceResult(
        current_percentage=current,
        safe_to_skip=safe_to_skip,
        classes_to_attend=classes_to_attend,
        status=status,
        explanation=explanation,
    )
