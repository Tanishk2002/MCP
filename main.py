"""Entry point: `python main.py server` or `python main.py ui`."""
import sys
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))


def start_server() -> None:
    from utils.config import config
    from server.mcp_server import mcp
    from utils.logger import get_logger

    logger = get_logger("main")
    logger.info("Starting MCP Server on %s:%s", config.mcp_server_host, config.mcp_server_port)
    mcp.run(transport="sse", host=config.mcp_server_host, port=config.mcp_server_port)


def start_ui() -> None:
    ui_path = ROOT / "ui" / "streamlit_app.py"
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", str(ui_path), "--server.headless=true"],
        check=True,
    )


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "help"
    match command:
        case "server":
            start_server()
        case "ui":
            start_ui()
        case _:
            print("Usage:")
            print("  python main.py server   # Start the MCP Server")
            print("  python main.py ui       # Start the Streamlit UI")
            sys.exit(1)
