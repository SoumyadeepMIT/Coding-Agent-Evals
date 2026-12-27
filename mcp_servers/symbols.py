"""Milestone 6: an MCP server with one tool, find_symbol, that finds Python definitions by name.

  uv run python mcp_servers/symbols.py path/to/project

It talks over stdin and stdout, so any MCP client can use it. It only reads files and never runs the code in them.
"""
import ast
import os
import re
import sys
from pathlib import Path

from mcp.server import MCPServer

SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", ".tox", "build", "dist"}
MAX_CHARS = 12_000  # about 3,000 tokens
MAX_PLACES = 40


def python_files(root: Path):
    for folder, dirs, files in os.walk(root):  # does not follow links to other folders
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for file in sorted(files):
            path = Path(folder) / file
            if file.endswith(".py") and not path.is_symlink():
                yield path


def is_test(path: str) -> bool:
    return any(part in ("test", "tests") or part.startswith("test_") for part in Path(path).parts)


def definitions(tree: ast.Module):
    """Yield (full name, first line, last line) of every function, class and assigned name outside functions."""
    def visit(body, prefix):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                yield prefix + node.name, first, node.end_lineno
                yield from visit(node.body, f"{prefix}{node.name}.")
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(target, ast.Name):
                        yield prefix + target.id, node.lineno, node.end_lineno
            elif isinstance(node, (ast.If, ast.Try, ast.With)):
                for block in ("body", "orelse", "finalbody"):
                    yield from visit(getattr(node, block, []), prefix)
                for handler in getattr(node, "handlers", []):
                    yield from visit(handler.body, prefix)

    yield from visit(tree.body, "")


def search(root: Path, name: str) -> str:
    """The text that find_symbol returns."""
    name = name.strip().removesuffix("()")
    last = name.rpartition(".")[2]
    if not last.isidentifier():
        return f"{name!r} is not a Python name. Give a name such as parse or Parser.parse."

    # Parsing is slow, so first pick the files that could define the name.
    could_define = re.compile(rf"\b(?:def|class)\s+{last}\b|^\s*{last}\s*[:=]|\b{last}\s*=", re.MULTILINE)
    found, unreadable = [], []
    for path in python_files(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        if not could_define.search(text):
            continue
        shown = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError, RecursionError):
            unreadable.append(shown)
            continue
        for full, first, end in definitions(tree):
            if full == name or full.endswith(f".{name}"):
                found.append((shown, first, end, full, text))

    note = f"\nCould not parse: {', '.join(unreadable[:10])}" if unreadable else ""
    if not found:
        return f"No definition of {name} in this project's Python files.{note}"

    found.sort(key=lambda f: is_test(f[0]))  # tests last
    out = [f"{len(found)} definition{'s' if len(found) > 1 else ''} of {name}:"]
    out += [f"{path}:{first}-{end}  {full}" for path, first, end, full, _ in found[:MAX_PLACES]]
    if len(found) > MAX_PLACES:
        out.append(f"... and {len(found) - MAX_PLACES} more. Use Class.{last} to narrow it down.")

    left = MAX_CHARS - sum(len(line) + 1 for line in out)
    for path, first, end, full, text in found:
        code = "\n".join(f"{n}\t{line}" for n, line in enumerate(text.split("\n")[first - 1:end], first))
        block = f"\n--- {path} ({full})\n{code}"
        if len(block) > left:
            if left > 1500:
                cut = block[:left].rpartition("\n")[0]
                out.append(f"{cut}\n[cut here, the definition ends at line {end}]")
            else:
                out.append("\n[no room for the code of the other definitions]")
            break
        out.append(block)
        left -= len(block)
    return "\n".join(out) + note


def make_server(root: Path) -> MCPServer:
    server = MCPServer("symbols", log_level="WARNING")

    @server.tool()
    def find_symbol(name: str) -> str:
        """Find where a Python function, class, method or variable is defined, and return its code with line numbers.

        Use this instead of grep when you know a name, for example one you saw in a call or an error message.
        Give a plain name such as parse, or Class.method such as Parser.parse if the name is common.
        """
        return search(root, name)

    return server


if __name__ == "__main__":
    make_server(Path(sys.argv[1]).resolve()).run()
