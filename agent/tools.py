"""Milestones 1 and 2: the tools the model can call. You write this file.

Contract the checks rely on:
  TOOLS                               list of tool definitions sent to the API (name, description, input_schema)
  run_tool(name, tool_input, root)    returns (text, is_error); never raises for a mistake the model made

`root` is the task's folder. The model must not be able to read or write anything outside it.
"""
from agent import sandbox  # noqa: F401  (you need it for run_command)
import os
from pathlib import Path

TOOLS: list[dict] = [
    {
        "name": "read_file",
        "description": "Read a text file. The path is relative to the project folder.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "For example src/main.py"}},
            "required": ["path"],
        },
    },
    {
        "name": "list_files",
        "description": "List files in a folder. The path is relative to the project folder.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "For example src/"}},
            "required": ["path"],
        },
    },
    {
        "name" : "write_file",
        "description" : "Write a text file. The path is relative to the project folder. If the file exists, it will be overwritten.",
        "input_schema" : {
            "type" : "object",
            "properties" : {
                "path" : {"type" : "string", "description" : "For example src/main.py"},
                "content" : {"type" : "string", "description" : "The content to write to the file"}
            },
            "required" : ["path", "content"]
        }
    },
    {
        "name": "edit_file",
        "description": "Edit a text file. The path is relative to the project folder. It replaces one exact piece of text. If the old text is not found, it does nothing.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "For example src/main.py"},
                "old": {"type": "string", "description": "The exact text to replace"},
                "new": {"type": "string", "description": "The new text to replace the old text with"}
            },
            "required": ["path", "old", "new"]
        }
    },
    {
        "name": "run_command",
        "description": (
            "Run a shell command in the project folder and return its output. "
            "Each command runs in a new container and is stopped after 30 seconds, "
            "so run only the tests you need, not a slow full test suite. "
            "Only files in the project folder are kept between commands. "
            "Files in /tmp, background processes and shell variables are lost. "
            "There is no network, so you can't install packages."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "For example 'ls -la'"},
            },
            "required": ["command"] 
        }
    }
]

def safe_path(root, path):
    """The full path, or None if it is outside root."""
    base = Path(root).resolve()
    full = (base / path).resolve()
    # return full if it is inside base, otherwise None
    if full.is_relative_to(base):
        return full
    return None

MAX_CHARS = 16_000

def shorten(text):
    if len(text) <= MAX_CHARS:
        return text
    half = MAX_CHARS // 2
    return text[:half] + f"\n\n... {len(text) - MAX_CHARS} characters left out ...\n\n" + text[-half:]

def run_tool(name: str, tool_input: dict, root: str) -> tuple[str, bool]:
    if name == "read_file":
        if not isinstance(tool_input, dict):
            return ("Tool input must be a JSON object", True)
        if "path" not in tool_input:
            return ("Tool input must have a 'path' field", True)
        path = safe_path(root, tool_input["path"])
        if path is None:
            return ("Tool input path is outside the project folder", True)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
                return (shorten(content), False)
        except FileNotFoundError:
            return (f"File not found: {tool_input['path']}. Use list_files to see what exists.", True)
        except OSError as e:
            return (f"Could not read {path}: {e.strerror}", True)
        
    if name == "list_files":
        if not isinstance(tool_input, dict):
            return ("Tool input must be a JSON object", True)
        if "path" not in tool_input:
            return ("Tool input must have a 'path' field", True)
        path = safe_path(root, tool_input["path"])
        if path is None:
            return ("Tool input path is outside the project folder", True)
        try:
            files = os.listdir(path)
            return ("\n".join(files), False)
        except FileNotFoundError:
            return (f"Folder not found: {tool_input['path']}. Use list_files to see what exists.", True)
        except OSError as e:
            return (f"Could not list {path}: {e.strerror}", True)
    if name == "write_file":
        if not isinstance(tool_input, dict):
            return ("Tool input must be a JSON object", True)
        if "path" not in tool_input or "content" not in tool_input:
            return ("Tool input must have 'path' and 'content' fields", True)
        path = safe_path(root, tool_input["path"])
        if path is None:
            return ("Tool input path is outside the project folder", True)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w") as f:
                f.write(tool_input["content"])
            return (f"Wrote to {tool_input['path']}", False)
        except OSError as e:
            return (f"Could not write to {path}: {e.strerror}", True)
    if name == "edit_file":
        if not isinstance(tool_input, dict):
            return ("Tool input must be a JSON object", True)
        if "path" not in tool_input or "old" not in tool_input or "new" not in tool_input:
            return ("Tool input must have 'path', 'old', and 'new' fields", True)
        path = safe_path(root, tool_input["path"])
        if path is None:
            return ("Tool input path is outside the project folder", True)
        try:
            with open(path, "r") as f:
                content = f.read()
            old = tool_input["old"]
            if old == "":
                return ("'old' must not be empty.", True)
            count = content.count(old)
            if count == 0:
                return ("'old' was not found. Read the file again and copy the text exactly.", True)
            if count > 1:
                return (f"'old' appears {count} times. Include more surrounding lines so it matches once.", True)
            new_content = content.replace(old, tool_input["new"])
            with open(path, "w") as f:
                f.write(new_content)
            return (f"Edited {tool_input['path']}", False)
        except FileNotFoundError:
            return (f"File not found: {tool_input['path']}. Use list_files to see what exists.", True)
        except OSError as e:
            return (f"Could not edit {path}: {e.strerror}", True)
        except UnicodeDecodeError:
            return (f"{tool_input['path']} is not a text file.", True)
    if name == "run_command":
        if not isinstance(tool_input, dict):
            return ("Tool input must be a JSON object", True)
        if "command" not in tool_input:
            return ("Tool input must have a 'command' field", True)
        code, output = sandbox.run(tool_input["command"], root, timeout=30)
        return (f"{shorten(output)}\n[exit code: {code}]", False)
    
    return (f"Unknown tool {name}", True)