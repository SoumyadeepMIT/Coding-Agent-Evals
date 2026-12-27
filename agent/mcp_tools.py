"""Milestone 6: use the tools of an MCP server in the agent.

The MCP library is async and the agent loop is not, so the connection lives in a background thread.
"""
import sys
from pathlib import Path

from anyio.from_thread import start_blocking_portal
from mcp import Client, MCPError, StdioServerParameters

SYMBOLS = Path(__file__).resolve().parent.parent / "mcp_servers" / "symbols.py"


class McpTools:
    """Starts the server for one workspace.   with McpTools(root) as mcp: run_agent(..., mcp=mcp)"""

    def __init__(self, root: str, server: Path = SYMBOLS):
        self._params = StdioServerParameters(command=sys.executable, args=[str(server), str(root)])
        self.calls = 0

    def __enter__(self):
        self._thread = start_blocking_portal()
        self._portal = self._thread.__enter__()
        try:
            self._connection = self._portal.wrap_async_context_manager(Client(self._params, read_timeout_seconds=60))
            self._client = self._connection.__enter__()
            listed = self._portal.call(self._client.list_tools).tools
        except BaseException:
            self._thread.__exit__(*sys.exc_info())
            raise
        # The same shape as TOOLS in agent/tools.py
        self.tools = [{"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
                      for t in listed]
        self.names = {t["name"] for t in self.tools}
        return self

    def __exit__(self, *error):
        try:
            self._connection.__exit__(*error)
        finally:
            self._thread.__exit__(*error)

    def call(self, name: str, args: dict) -> tuple[str, bool]:
        """Run a tool on the server. Returns (text, is_error), like run_tool."""
        self.calls += 1
        try:
            result = self._portal.call(self._client.call_tool, name, args)
        except MCPError as e:
            return f"{name} failed: {e}", True
        return "\n".join(b.text for b in result.content if b.type == "text") or "(empty)", bool(result.is_error)
