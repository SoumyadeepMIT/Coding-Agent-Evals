"""Runs a shell command chosen by the model. Provided for you, because a mistake here can hurt your Mac.

Each command runs in a throwaway Docker container that has no network and can see only the task's folder.
Build the image once:  docker build -t agent-lab-sandbox sandbox/

AGENT_SANDBOX=off runs commands directly on your machine. The checks use it, because their
commands are fixed. Never use it with a real model.
"""
import os
import signal
import subprocess
import uuid

IMAGE = "agent-lab-sandbox"


def run(command: str, root: str, timeout: float = 30) -> tuple[int, str]:
    """Run `command` in `root`. Returns (exit code, stdout and stderr together). A timeout returns code 124."""
    root = os.path.realpath(root)
    name = None
    if os.environ.get("AGENT_SANDBOX") == "off":
        argv = ["/bin/sh", "-c", command]
    else:
        name = f"agent-lab-{uuid.uuid4().hex[:12]}"
        argv = [
            "docker", "run", "--rm", "--name", name,
            "--network", "none", "--memory", "1g", "--cpus", "1", "--pids-limit", "256",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-v", f"{root}:/work", "-w", "/work",
            IMAGE, "/bin/sh", "-c", command,
        ]
    proc = subprocess.Popen(
        argv, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace", start_new_session=True,
    )
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if name:
            subprocess.run(["docker", "kill", name], capture_output=True)
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, _ = proc.communicate()
        return 124, out + f"\n[timed out after {timeout:g}s]"
    if name and proc.returncode == 125:
        # 125 is Docker's own failure (not running, image missing), not the command's.
        raise RuntimeError(f"Docker could not start the sandbox: {out.strip()}")
    return proc.returncode, out
