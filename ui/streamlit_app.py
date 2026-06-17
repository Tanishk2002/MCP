"""Streamlit UI for the Student Study Assistant MCP."""
import asyncio
import sys
import os
from pathlib import Path

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from client.agent import StudyAssistantAgent

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Student Study Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
.tool-badge {
    background: #1a1a2e; color: #e0e0e0; border-left: 4px solid #4fc3f7;
    padding: 8px 12px; border-radius: 4px; font-size: 0.85rem; margin: 4px 0;
}
.tool-log {
    background: #0d1117; color: #58a6ff; border: 1px solid #21262d;
    padding: 10px; border-radius: 6px; font-family: monospace; font-size: 0.8rem;
}
.status-ok  { color: #3fb950; font-weight: bold; }
.status-err { color: #f85149; font-weight: bold; }
</style>
""", unsafe_allow_html=True)


# ── Session state helpers ────────────────────────────────────────────────────
def _init_state() -> None:
    defaults = {
        "messages": [],          # {role, content}
        "tool_logs": [],          # list of tool call dicts per turn
        "agent": None,
        "agent_ready": False,
        "agent_error": None,
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def _get_agent() -> StudyAssistantAgent:
    if st.session_state.agent is None:
        st.session_state.agent = StudyAssistantAgent()
    return st.session_state.agent


# ── Sidebar ──────────────────────────────────────────────────────────────────
def render_sidebar() -> str | None:
    """Render sidebar; return quick-action prompt if triggered."""
    with st.sidebar:
        st.title("🎓 Study Assistant")
        st.caption("Powered by Gemini 2.5 Flash + MCP")

        # Server status
        st.divider()
        st.subheader("🔌 MCP Server")
        if st.session_state.agent_ready:
            agent: StudyAssistantAgent = st.session_state.agent
            st.markdown('<span class="status-ok">● Connected</span>', unsafe_allow_html=True)
            for t in agent.available_tools:
                st.markdown(f'<div class="tool-badge">🔧 {t}</div>', unsafe_allow_html=True)
        elif st.session_state.agent_error:
            st.markdown('<span class="status-err">● Connection Failed</span>', unsafe_allow_html=True)
            st.caption(st.session_state.agent_error)
        else:
            st.markdown("⏳ Not initialised")

        # Tool overview
        st.divider()
        st.subheader("📚 Available Tools")
        tools_info = {
            "cgpa_calculator": "Calculate & project your CGPA",
            "attendance_calculator": "Check attendance & safe skips",
            "study_plan_generator": "Get a personalised study plan",
            "exam_countdown": "Days left + weekly milestones",
        }
        for name, desc in tools_info.items():
            with st.expander(f"🔧 {name}"):
                st.caption(desc)

        # Quick actions
        st.divider()
        st.subheader("⚡ Quick Actions")
        quick_actions = {
            "📊 Calculate my CGPA": "My current CGPA is 7.5 with 60 credits. I got 8.2 GPA in my latest semester with 20 credits. What is my updated CGPA?",
            "📅 Check attendance": "I attended 42 out of 60 classes. Required attendance is 75%. Am I safe?",
            "📝 Create study plan": "Create a study plan for Mathematics, Physics, and Chemistry over 7 days with 4 hours per day. I'm weak in Physics.",
            "⏰ Exam countdown": f"My exam is on 2025-09-15. How many days left and what should I focus on each week?",
        }
        selected_action = None
        for label, prompt in quick_actions.items():
            if st.button(label, use_container_width=True):
                selected_action = prompt

        # Tool execution log
        if st.session_state.tool_logs:
            st.divider()
            st.subheader("🔍 Tool Execution Logs")
            for i, log_entry in enumerate(reversed(st.session_state.tool_logs[-5:])):
                with st.expander(f"Turn {len(st.session_state.tool_logs) - i}"):
                    for tc in log_entry:
                        st.markdown(
                            f'<div class="tool-log">🔧 <b>{tc["tool"]}</b><br>{tc["args"]}</div>',
                            unsafe_allow_html=True,
                        )

        # Clear chat
        st.divider()
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.tool_logs = []
            st.rerun()

    return selected_action


# ── Agent initialisation ─────────────────────────────────────────────────────
def maybe_init_agent() -> None:
    if st.session_state.agent_ready or st.session_state.agent_error:
        return
    with st.spinner("🔌 Connecting to MCP Server and discovering tools…"):
        try:
            agent = _get_agent()
            agent.initialize_sync()
            st.session_state.agent_ready = True
        except Exception as exc:
            st.session_state.agent_error = str(exc)


# ── Chat rendering ────────────────────────────────────────────────────────────
def render_chat() -> None:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])


# ── Handle user input ─────────────────────────────────────────────────────────
def handle_input(user_input: str) -> None:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    agent = _get_agent()
    history = st.session_state.messages[:-1]  # exclude current message

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        with st.spinner("🤔 Thinking…"):
            response = agent.invoke(user_input, chat_history=history)

        if response.error:
            full_response = f"❌ **Error:** {response.error}"
        else:
            full_response = response.answer

            # Show tool invocations inline
            if response.tool_calls:
                tool_summary = "\n".join(
                    f"- 🔧 `{tc['tool']}` → {tc['args']}" for tc in response.tool_calls
                )
                full_response = f"**MCP Tools Invoked:**\n{tool_summary}\n\n---\n\n{full_response}"
                st.session_state.tool_logs.append(response.tool_calls)

        response_placeholder.markdown(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})


# ── Main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    _init_state()
    maybe_init_agent()
    quick_action = render_sidebar()

    st.title("🎓 Student Study Assistant")
    st.caption("Ask me anything about your CGPA, attendance, study plan, or exam countdown!")

    # Connection error banner
    if st.session_state.agent_error:
        st.error(
            f"⚠️ Could not connect to MCP Server: {st.session_state.agent_error}\n\n"
            "Make sure the server is running: `python main.py server`"
        )
        if st.button("🔄 Retry Connection"):
            st.session_state.agent_error = None
            st.session_state.agent = None
            st.rerun()
        return

    render_chat()

    # Quick action pre-fill
    if quick_action:
        handle_input(quick_action)
        st.rerun()

    # User chat input
    if user_input := st.chat_input("Ask about CGPA, attendance, study plan, exam countdown…"):
        handle_input(user_input)


if __name__ == "__main__":
    main()
