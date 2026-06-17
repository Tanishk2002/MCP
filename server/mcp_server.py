"""FastMCP Server — exposes academic tools over MCP protocol (SSE transport)."""
import json
from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from server.cgpa_tool import calculate_cgpa
from server.attendance_tool import calculate_attendance
from server.study_plan_tool import generate_study_plan
from server.exam_tool import calculate_exam_countdown
from utils.logger import get_logger

logger = get_logger(__name__)

mcp = FastMCP(
    name="StudentStudyAssistantMCP",
    instructions=(
        "You are a student academic assistant. Use the provided tools to help "
        "students with CGPA calculation, attendance tracking, study planning, and exam preparation."
    ),
)


# ── Tool 1: CGPA Calculator ──────────────────────────────────────────────────
@mcp.tool()
def cgpa_calculator(
    current_cgpa: Annotated[float, Field(ge=0.0, le=10.0, description="Current cumulative CGPA (0–10)")],
    completed_credits: Annotated[int, Field(ge=0, description="Total credits completed so far")],
    new_semester_gpa: Annotated[float, Field(ge=0.0, le=10.0, description="GPA earned in the new semester (0–10)")],
    new_semester_credits: Annotated[int, Field(ge=1, description="Credits in the new semester")],
) -> str:
    """Calculate updated CGPA after adding a new semester's results."""
    logger.info("cgpa_calculator called: cgpa=%s, credits=%s, new_gpa=%s, new_credits=%s",
                current_cgpa, completed_credits, new_semester_gpa, new_semester_credits)
    result = calculate_cgpa(current_cgpa, completed_credits, new_semester_gpa, new_semester_credits)
    return json.dumps({
        "updated_cgpa": result.updated_cgpa,
        "change": result.projected_improvement,
        "explanation": result.explanation,
    })


# ── Tool 2: Attendance Calculator ───────────────────────────────────────────
@mcp.tool()
def attendance_calculator(
    attended_classes: Annotated[int, Field(ge=0, description="Number of classes attended")],
    total_classes: Annotated[int, Field(ge=1, description="Total classes held so far")],
    required_percentage: Annotated[float, Field(gt=0.0, le=100.0, description="Minimum required attendance %")],
) -> str:
    """Calculate attendance status, safe classes to skip, and classes needed."""
    logger.info("attendance_calculator called: attended=%s, total=%s, required=%s%%",
                attended_classes, total_classes, required_percentage)
    result = calculate_attendance(attended_classes, total_classes, required_percentage)
    return json.dumps({
        "current_percentage": result.current_percentage,
        "safe_to_skip": result.safe_to_skip,
        "classes_to_attend": result.classes_to_attend,
        "status": result.status,
        "explanation": result.explanation,
    })


# ── Tool 3: Study Plan Generator ────────────────────────────────────────────
@mcp.tool()
def study_plan_generator(
    subjects: Annotated[list[str], Field(min_length=1, description="List of subjects to study")],
    available_days: Annotated[int, Field(ge=1, description="Number of days available for studying")],
    daily_study_hours: Annotated[float, Field(ge=0.5, le=16.0, description="Hours available to study per day")],
    weak_subjects: Annotated[list[str] | None, Field(default=None, description="Subjects needing extra focus")] = None,
) -> str:
    """Generate a personalised day-wise study plan with priority recommendations."""
    logger.info("study_plan_generator called: subjects=%s, days=%s, hours/day=%s",
                subjects, available_days, daily_study_hours)
    result = generate_study_plan(subjects, available_days, daily_study_hours, weak_subjects)
    return json.dumps({
        "summary": result.summary,
        "priority_order": result.priority_order,
        "schedule": result.schedule,
        "recommendations": result.recommendations,
    })


# ── Tool 4: Exam Countdown ───────────────────────────────────────────────────
@mcp.tool()
def exam_countdown(
    exam_date: Annotated[str, Field(description="Exam date in YYYY-MM-DD or DD-MM-YYYY format")],
) -> str:
    """Calculate days until exam, generate weekly milestones and prep suggestions."""
    logger.info("exam_countdown called: exam_date=%s", exam_date)
    result = calculate_exam_countdown(exam_date)
    return json.dumps({
        "days_remaining": result.days_remaining,
        "exam_date": result.exam_date,
        "urgency": result.urgency,
        "weekly_milestones": result.weekly_milestones,
        "suggestions": result.suggestions,
    })


if __name__ == "__main__":
    import sys
    from utils.config import config
    host = config.mcp_server_host
    port = config.mcp_server_port
    logger.info("Starting MCP Server on %s:%s", host, port)
    mcp.run(transport="sse", host=host, port=port)
