"""Hand recorded footage to a production project."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import Settings
from .errors import ConflictError, NotFoundError, ValidationError
from .media import find_ffmpeg
from .narration import GENERATED_NOTE, _write_json, project_dir
from .production import _clock, _run
from .storage import JobStore, allowed_path, read_json


CLIP_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
CAPTURE_DIR = Path("public") / "capture"


def probe_video(ffmpeg: str, path: Path) -> Dict[str, Any]:
    output = _run(ffmpeg, ["-i", str(path), "-f", "null", "-"])
    size = re.search(r"Video:.*?\b(\d{2,5})x(\d{2,5})\b", output)
    times = re.findall(r"time=(\d+:\d{2}:\d{2}(?:\.\d+)?)", output)
    if not size or not times:
        raise ValidationError(f"video could not be read: {path.name}")
    rate = re.search(r"([\d.]+)\s*fps", output)
    return {
        "width": int(size.group(1)),
        "height": int(size.group(2)),
        "seconds": round(_clock(times[-1]), 2),
        "fps": float(rate.group(1)) if rate else None,
    }


def _job_source(store: JobStore, job_id: str) -> Dict[str, Any]:
    status = store.get_status(job_id)
    if status.get("state") != "SUCCEEDED":
        raise ConflictError(
            f"recording job is {status.get('state')}; only a succeeded job "
            "can be used as footage"
        )
    video = store.job_dir(job_id) / "artifacts" / "video.mp4"
    if not video.is_file():
        raise NotFoundError("the recording job has no video.mp4 artifact")
    marks: List[Dict[str, Any]] = []
    manifest_path = store.job_dir(job_id) / "manifest.json"
    if manifest_path.is_file():
        for step in read_json(manifest_path).get("steps", []):
            start = step.get("video_start_ms")
            if isinstance(step.get("step_id"), str) and isinstance(
                start, (int, float)
            ):
                marks.append(
                    {"name": step["step_id"], "sec": round(start / 1000, 3)}
                )
    return {"path": video, "marks": marks}


def import_production_footage(
    settings: Settings,
    store: JobStore,
    *,
    project: str,
    name: str,
    job_id: Optional[str] = None,
    video_path: Optional[str] = None,
    replace: bool = False,
) -> Dict[str, Any]:
    if not isinstance(name, str) or not CLIP_NAME.match(name):
        raise ValidationError(
            "name must be lowercase letters, digits, or hyphens"
        )
    if (job_id is None) == (video_path is None):
        raise ValidationError("give exactly one of job_id or video_path")
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise ValidationError("FFmpeg is required to read the footage")
    folder = project_dir(settings, project)
    if job_id is not None:
        source = _job_source(store, job_id)
    else:
        path = allowed_path(
            Path(str(video_path)),
            (
                *settings.effective_production_roots,
                *settings.allowed_guide_roots,
            ),
        )
        if not path.is_file() or path.suffix.lower() != ".mp4":
            raise NotFoundError(f"MP4 file not found: {path}")
        source = {"path": path, "marks": []}
    info = probe_video(ffmpeg, source["path"])

    target = folder / CAPTURE_DIR / f"{name}.mp4"
    if target.exists() and not replace:
        raise ConflictError(
            f"clip '{name}' already exists; pass replace to overwrite it"
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source["path"], target)

    registry_path = folder / "src" / "clips.json"
    registry: Dict[str, Any] = {}
    if registry_path.is_file():
        try:
            loaded = json.loads(registry_path.read_text(encoding="utf-8"))
            if isinstance(loaded.get("clips"), dict):
                registry = loaded["clips"]
        except json.JSONDecodeError:
            registry = {}
    registry[name] = {
        "width": info["width"],
        "height": info["height"],
        "seconds": info["seconds"],
        "marks": source["marks"],
    }
    _write_json(registry_path, {"note": GENERATED_NOTE, "clips": registry})
    return {
        "clip": name,
        "file": f"capture/{name}.mp4",
        **info,
        "marks": source["marks"],
        "clips_file": str(registry_path),
        "next": (
            f"Use clip=\"{name}\" in ProductWindow or PhoneFrame. Refer to "
            "times in the recording by mark name or with a cut table, and "
            "derive every zoom and highlight time from them."
        ),
    }
