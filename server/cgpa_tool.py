"""CGPA calculation logic."""
from dataclasses import dataclass


@dataclass
class CGPAResult:
    updated_cgpa: float
    projected_improvement: float
    explanation: str


def calculate_cgpa(
    current_cgpa: float,
    completed_credits: int,
    new_semester_gpa: float,
    new_semester_credits: int,
) -> CGPAResult:
    # Validation
    if not (0.0 <= current_cgpa <= 10.0):
        raise ValueError(f"current_cgpa must be between 0 and 10, got {current_cgpa}")
    if completed_credits < 0:
        raise ValueError("completed_credits cannot be negative")
    if not (0.0 <= new_semester_gpa <= 10.0):
        raise ValueError(f"new_semester_gpa must be between 0 and 10, got {new_semester_gpa}")
    if new_semester_credits <= 0:
        raise ValueError("new_semester_credits must be positive")

    total_credits = completed_credits + new_semester_credits
    total_grade_points = (current_cgpa * completed_credits) + (new_semester_gpa * new_semester_credits)
    updated_cgpa = round(total_grade_points / total_credits, 4)
    improvement = round(updated_cgpa - current_cgpa, 4)

    direction = "increase" if improvement > 0 else "decrease" if improvement < 0 else "no change"
    explanation = (
        f"Previous CGPA: {current_cgpa} over {completed_credits} credits. "
        f"New semester GPA: {new_semester_gpa} over {new_semester_credits} credits. "
        f"Updated CGPA: {updated_cgpa} ({direction} of {abs(improvement)} points). "
        f"Total credits: {total_credits}."
    )
    return CGPAResult(
        updated_cgpa=updated_cgpa,
        projected_improvement=improvement,
        explanation=explanation,
    )
