"""Background render of a production project."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from .config import Settings
from .errors import ConflictError, NotFoundError, ValidationError
from .narration import project_dir


OUTPUT_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
COMPOSITION = re.compile(r"^[A-Za-z][A-Za-z0-9-]{0,62}$")
RENDER_ID = re.compile(r"^[a-f0-9]{12}$")
_PROCESSES: Dict[str, "subprocess.Popen[Any]"] = {}


def _renders_root(settings: Settings) -> Path:
    root = settings.data_root / "production-renders"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _tail(path: Path, limit: int = 1500) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")[-limit:]


def render_production(
    settings: Settings,
    *,
    project: str,
    output_name: str = "video",
    composition: str = "Video",
    concurrency: int = 4,
) -> Dict[str, Any]:
    if not isinstance(output_name, str) or not OUTPUT_NAME.match(output_name):
        raise ValidationError(
            "output_name must be lowercase letters, digits, or hyphens"
        )
    if not isinstance(composition, str) or not COMPOSITION.match(composition):
        raise ValidationError("composition is invalid")
    if not isinstance(concurrency, int) or not 1 <= concurrency <= 16:
        raise ValidationError("concurrency must be 1 to 16")
    npx = shutil.which("npx")
    if not npx:
        raise ValidationError("Node.js with npx is required to render")
    folder = project_dir(settings, project)
    if not (folder / "node_modules").exists():
        raise ValidationError(
            "dependencies are not installed; run `npm install` in "
            f"{folder} first (the server does not download packages)"
        )
    root = _renders_root(settings)
    for record_path in root.glob("*.json"):
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if record.get("project") == project and get_production_render(
            settings, render_id=record["render_id"]
        )["status"] == "running":
            raise ConflictError(
                f"render {record['render_id']} is still running for this "
                "project"
            )
    render_id = uuid.uuid4().hex[:12]
    output = folder / "out" / f"{output_name}.mp4"
    output.parent.mkdir(parents=True, exist_ok=True)
    log_path = root / f"{render_id}.log"
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [
                npx, "remotion", "render", composition, str(output),
                "--codec", "h264", "--crf", "18",
                f"--concurrency={concurrency}", "--log=error",
            ],
            cwd=str(folder),
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    _PROCESSES[render_id] = process
    record = {
        "render_id": render_id,
        "project": project,
        "pid": process.pid,
        "output_path": str(output),
        "log_path": str(log_path),
        "started_at": time.time(),
    }
    (root / f"{render_id}.json").write_text(
        json.dumps(record, indent=2), encoding="utf-8"
    )
    return {
        "render_id": render_id,
        "status": "running",
        "output_path": str(output),
        "next": "Poll get_production_render until it is no longer running.",
    }


def get_production_render(
    settings: Settings, *, render_id: str
) -> Dict[str, Any]:
    if not isinstance(render_id, str) or not RENDER_ID.match(render_id):
        raise ValidationError("render_id is invalid")
    record_path = _renders_root(settings) / f"{render_id}.json"
    if not record_path.is_file():
        raise NotFoundError(f"render not found: {render_id}")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    output = Path(record["output_path"])
    log_path = Path(record["log_path"])
    process = _PROCESSES.get(render_id)
    exit_code: Optional[int] = None
    if process is not None:
        exit_code = process.poll()
        running = exit_code is None
    else:
        running = _alive(int(record["pid"]))
    fresh = output.is_file() and output.stat().st_mtime >= record["started_at"]
    if running:
        status = "running"
    elif (exit_code in (0, None)) and fresh:
        status = "succeeded"
    else:
        status = "failed"
    result: Dict[str, Any] = {
        "render_id": render_id,
        "status": status,
        "output_path": str(output) if status == "succeeded" else None,
        "elapsed_seconds": round(time.time() - record["started_at"], 1),
    }
    if status == "failed":
        result["log_tail"] = _tail(log_path)
    if status == "succeeded":
        result["next"] = (
            "Run check_production on output_path with the script."
        )
    return result
