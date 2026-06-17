# 🎓 Student Study Assistant — MCP

AI-powered academic assistant built with **FastMCP**, **Gemini 2.5 Flash**, **LangChain**, and **Streamlit**.

## Architecture

```
User → Streamlit UI → Gemini LLM (LangChain Agent)
                           ↓
                      MCP Client
                           ↓
                      MCP Server (FastMCP / SSE)
                           ↓
             ┌─────────────┼──────────────┬─────────────┐
        cgpa_calculator  attendance  study_plan  exam_countdown
```

The LLM **never calls Python functions directly** — all tool access flows through the MCP Server.

## Setup

### 1. Clone & install
```bash
cd student-study-assistant-mcp
pip install -r requirements.txt
```

### 2. Configure environment
```bash
cp .env.example .env
# Edit .env and set your GEMINI_API_KEY (and optionally LANGSMITH_API_KEY)
```

### 3. Start MCP Server (Terminal 1)
```bash
python main.py server
```

### 4. Start Streamlit UI (Terminal 2)
```bash
python main.py ui
# or directly:
streamlit run ui/streamlit_app.py
```

Open http://localhost:8501 in your browser.

## Tools

| Tool | Description |
|---|---|
| `cgpa_calculator` | Calculates updated CGPA after a new semester |
| `attendance_calculator` | Checks attendance %, safe skips, and catch-up classes |
| `study_plan_generator` | Generates a day-wise personalised study plan |
| `exam_countdown` | Days to exam + weekly milestones |

## Example Queries

- *"My CGPA is 7.8 with 80 credits. I got 8.5 GPA in 22 new credits. What's my updated CGPA?"*
- *"I attended 38 of 55 classes. Required is 75%. Can I skip more?"*
- *"Make a 10-day study plan for Maths, Physics, Chemistry, Biology (4h/day). I'm weak in Chemistry."*
- *"My exam is on 2025-10-20. How many days left and what should I do each week?"*

## LangSmith Tracing

Set `LANGSMITH_API_KEY` and `LANGCHAIN_TRACING_V2=true` in `.env` to enable full agent and tool call tracing on https://smith.langchain.com.

## Guardrails

- CGPA must be 0–10; rejected otherwise
- Attendance cannot be negative or exceed total classes
- Exam dates must be in the future
- All tool parameters validated via Pydantic before MCP invocation
