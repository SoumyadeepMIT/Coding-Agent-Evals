"""Builds the status page.   python build.py"""
import json
from pathlib import Path

HERE = Path(__file__).parent


def summarize(services):
    """Return the uptime of each service in percent, rounded to one decimal, and the overall state."""
    uptime = {}
    for service in services:
        checks = service["checks"]
        uptime[service["name"]] = round(100 * service["ok"] / checks, 1) if checks else None
    lowest = min((u for u in uptime.values() if u is not None), default=100)
    return {"uptime": uptime, "state": "ok" if lowest >= 99 else "degraded"}


def main():
    services = json.loads((HERE / "config" / "services.json").read_text())
    page = summarize(services)
    (HERE / "public").mkdir(exist_ok=True)
    (HERE / "public" / "status.json").write_text(json.dumps(page, indent=2))
    print(f"Built public/status.json with {len(page['uptime'])} services")


if __name__ == "__main__":
    main()
