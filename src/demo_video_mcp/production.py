"""Production stage: runtime status, project scaffold, pre-delivery checks.

The host model writes narration and scene code. This module only runs
deterministic work: copying the template, probing tools, and measuring a
rendered video.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import re
import shutil
import subprocess
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from .config import Settings
from .errors import ConflictError, NotFoundError, ValidationError
from .media import find_ffmpeg
from .storage import allowed_path


PROJECT_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
COPY_IGNORE = shutil.ignore_patterns("node_modules", "out", ".DS_Store")
SUBPROCESS_TIMEOUT = 900

DEFAULT_LOUDNESS_TARGET = -16.0
DEFAULT_LOUDNESS_TOLERANCE = 2.0
DEFAULT_TRUE_PEAK_MAX = -1.0
DURATION_TOLERANCE = 0.5
SILENCE_MEAN_DB = -50.0
QUIET_BELOW_PROGRAM_DB = 18.0
MINIMUM_EXTRA_CHARS = 4


# ---------------------------------------------------------------------------
# Runtime status
# ---------------------------------------------------------------------------


def _version(command: Sequence[str]) -> Optional[str]:
    try:
        result = subprocess.run(
            list(command),
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = (result.stdout or result.stderr).strip().splitlines()
    return lines[0].strip() if lines else None


def find_stt(settings: Settings) -> Optional[str]:
    if settings.stt_bin:
        candidate = Path(settings.stt_bin).expanduser()
        if candidate.is_file():
            return str(candidate)
        return shutil.which(settings.stt_bin)
    for name in ("whisper-cli", "whisper-cpp"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _stt_model(settings: Settings) -> Optional[Path]:
    if not settings.stt_model:
        return None
    model = Path(settings.stt_model).expanduser()
    return model if model.is_file() else None


def production_runtime_status(settings: Settings) -> Dict[str, Any]:
    node = shutil.which("node")
    npx = shutil.which("npx")
    ffmpeg = find_ffmpeg()
    stt = find_stt(settings)
    model = _stt_model(settings)
    template = settings.production_template_dir
    tools = {
        "node": {
            "found": bool(node),
            "version": _version([node, "--version"]) if node else None,
        },
        "npx": {"found": bool(npx)},
        "ffmpeg": {
            "found": bool(ffmpeg),
            "version": _version([ffmpeg, "-version"]) if ffmpeg else None,
        },
        "speech_to_text": {
            "found": bool(stt),
            "model_found": bool(model),
            "configure": (
                "Set DEMO_VIDEO_STT_BIN to a whisper.cpp compatible CLI and "
                "DEMO_VIDEO_STT_MODEL to its model file."
            ),
        },
        "template": {"found": (template / "package.json").is_file()},
    }
    missing = []
    if not node or not npx:
        missing.append("Node.js with npx (editing and rendering)")
    if not ffmpeg:
        missing.append("FFmpeg (all checks)")
    if not stt or not model:
        missing.append(
            "speech-to-text CLI and model (narration check is skipped)"
        )
    return {
        "tools": tools,
        "ready": {
            "create_project": tools["template"]["found"],
            "edit_and_render": bool(node and npx),
            "checks": bool(ffmpeg),
            "narration_check": bool(ffmpeg and stt and model),
        },
        "missing": missing,
        "production_roots": [
            str(root) for root in settings.effective_production_roots
        ],
        "guides": production_guides(settings),
    }


def production_guides(settings: Settings) -> List[str]:
    """Paths to pass to read_video_guide, index first."""
    folder = settings.production_guides_dir
    if not folder.is_dir():
        return []
    paths = sorted(folder.glob("*.md"), key=lambda p: (p.name != "README.md", p.name))
    return [str(path) for path in paths]


# ---------------------------------------------------------------------------
# Project scaffold
# ---------------------------------------------------------------------------


def create_production_project(
    settings: Settings,
    *,
    name: str,
    theme_path: Optional[str] = None,
) -> Dict[str, Any]:
    if not isinstance(name, str) or not PROJECT_NAME.match(name):
        raise ValidationError(
            "name must be lowercase letters, digits, or hyphens (max 63)"
        )
    template = settings.production_template_dir
    if not (template / "package.json").is_file():
        raise NotFoundError(f"production template not found: {template}")
    root = settings.effective_production_roots[0]
    root.mkdir(parents=True, exist_ok=True)
    target = root / name
    if target.exists():
        raise ConflictError(f"project already exists: {target}")

    theme: Optional[Dict[str, Any]] = None
    if theme_path is not None:
        source = allowed_path(
            Path(theme_path),
            (*settings.allowed_guide_roots, *settings.plugin_dirs),
        )
        if source.suffix.lower() != ".json" or not source.is_file():
            raise ValidationError("theme_path must be an existing JSON file")
        try:
            loaded = json.loads(source.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValidationError(f"theme is not valid JSON: {error}")
        if not isinstance(loaded, dict):
            raise ValidationError("theme must be a JSON object")
        theme = loaded

    shutil.copytree(template, target, ignore=COPY_IGNORE)
    if theme is not None:
        base_path = target / "src" / "theme.json"
        base = json.loads(base_path.read_text(encoding="utf-8"))
        merged = _merge(base, theme)
        base_path.write_text(
            json.dumps(merged, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return {
        "project_dir": str(target),
        "theme_applied": theme is not None,
        "next_steps": [
            "Run `npm install` in project_dir (downloads dependencies).",
            "Read the production guides with read_video_guide before "
            "writing narration or scenes.",
            "Write scenes under src/scenes and register them in "
            "src/Video.tsx. Do not edit src/narration.json by hand.",
            "Render, then call check_production with the MP4 path.",
        ],
    }


def _merge(base: Dict[str, Any], override: Mapping[str, Any]) -> Dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


# ---------------------------------------------------------------------------
# Pre-delivery checks
# ---------------------------------------------------------------------------


def _run(ffmpeg: str, arguments: Sequence[str]) -> str:
    try:
        result = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostdin", *arguments],
            check=False,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=SUBPROCESS_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        raise ValidationError("media analysis timed out")
    return result.stderr


def _clock(text: str) -> float:
    hours, minutes, seconds = text.split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def _stream_duration(ffmpeg: str, path: Path, kind: str) -> Optional[float]:
    output = _run(
        ffmpeg,
        ["-i", str(path), "-map", f"0:{kind}:0", "-c", "copy", "-f", "null", "-"],
    )
    times = re.findall(r"time=(\d+:\d{2}:\d{2}(?:\.\d+)?)", output)
    return _clock(times[-1]) if times else None


def check_loudness(
    ffmpeg: str,
    path: Path,
    *,
    target: float,
    tolerance: float,
    true_peak_max: float,
) -> Dict[str, Any]:
    output = _run(
        ffmpeg,
        ["-i", str(path), "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
    )
    match = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", output, re.S)
    if not match:
        return {
            "status": "skipped",
            "reason": "no audio stream or loudness could not be measured",
        }
    data = json.loads(match.group(0))
    integrated = float(data["input_i"])
    true_peak = float(data["input_tp"])
    problems = []
    if abs(integrated - target) > tolerance:
        problems.append(
            f"integrated loudness {integrated:.1f} LUFS is outside "
            f"{target:.1f} ± {tolerance:.1f}"
        )
    if true_peak > true_peak_max:
        problems.append(
            f"true peak {true_peak:.1f} dBTP is above {true_peak_max:.1f}"
        )
    return {
        "status": "warn" if problems else "pass",
        "integrated_lufs": integrated,
        "true_peak_dbtp": true_peak,
        "loudness_range_lu": float(data.get("input_lra", 0.0)),
        "target_lufs": target,
        "problems": problems,
    }


def check_black(ffmpeg: str, path: Path) -> Dict[str, Any]:
    output = _run(
        ffmpeg,
        ["-i", str(path), "-an", "-vf", "blackdetect=d=0.4:pix_th=0.10", "-f", "null", "-"],
    )
    intervals = [
        {
            "start": round(float(start), 2),
            "end": round(float(end), 2),
            "seconds": round(float(duration), 2),
        }
        for start, end, duration in re.findall(
            r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)",
            output,
        )
    ]
    return {
        "status": "warn" if intervals else "pass",
        "intervals": intervals,
        "note": (
            "Intended fades and dark scenes also appear here. Confirm each "
            "interval against the plan."
            if intervals
            else ""
        ),
    }


def check_duration(
    ffmpeg: str,
    path: Path,
    planned_seconds: Optional[float],
) -> Dict[str, Any]:
    video = _stream_duration(ffmpeg, path, "v")
    audio = _stream_duration(ffmpeg, path, "a")
    if video is None:
        return {"status": "fail", "reason": "no readable video stream"}
    problems = []
    if audio is not None and abs(video - audio) > DURATION_TOLERANCE:
        problems.append(
            f"video {video:.2f}s and audio {audio:.2f}s differ by "
            f"{abs(video - audio):.2f}s"
        )
    if planned_seconds is not None:
        difference = video - planned_seconds
        if abs(difference) > max(DURATION_TOLERANCE, planned_seconds * 0.05):
            problems.append(
                f"video is {difference:+.1f}s against the planned "
                f"{planned_seconds:.1f}s"
            )
    return {
        "status": "warn" if problems else "pass",
        "video_seconds": round(video, 3),
        "audio_seconds": round(audio, 3) if audio is not None else None,
        "planned_seconds": planned_seconds,
        "problems": problems,
    }


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    return "".join(char for char in text if char.isalnum())


def parse_transcript(output: str) -> List[Dict[str, Any]]:
    segments = []
    pattern = re.compile(
        r"^\[(\d+:\d{2}:\d{2}\.\d+)\s+-->\s+(\d+:\d{2}:\d{2}\.\d+)\]\s*(.*)$"
    )
    for line in output.splitlines():
        match = pattern.match(line.strip())
        if not match:
            continue
        text = match.group(3).strip()
        if not text:
            continue
        segments.append(
            {
                "start": _clock(match.group(1)),
                "end": _clock(match.group(2)),
                "text": text,
            }
        )
    return segments


def compare_narration(
    script: Sequence[str],
    segments: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Align the script with a transcript and list the differences."""
    expected = ""
    owners: List[int] = []
    for index, sentence in enumerate(script):
        normalized = _normalize(sentence)
        expected += normalized
        owners.extend([index] * len(normalized))
    heard = ""
    times: List[float] = []
    sources: List[int] = []
    for position, segment in enumerate(segments):
        normalized = _normalize(str(segment["text"]))
        if not normalized:
            continue
        span = float(segment["end"]) - float(segment["start"])
        for offset in range(len(normalized)):
            times.append(
                float(segment["start"]) + span * offset / len(normalized)
            )
            sources.append(position)
        heard += normalized
    if not expected or not heard:
        return {"ratio": 0.0, "differences": [], "extra": []}

    matcher = difflib.SequenceMatcher(None, expected, heard, autojunk=False)
    differences: List[Dict[str, Any]] = []
    extra: List[Dict[str, Any]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        at = times[min(j1, len(times) - 1)]
        until = times[min(max(j2 - 1, j1), len(times) - 1)]
        if tag == "insert":
            # Report unscripted speech per transcript segment so that a
            # short recognizer artifact is not averaged into real speech.
            start = j1
            while start < j2:
                stop = start
                while stop < j2 and sources[stop] == sources[start]:
                    stop += 1
                if stop - start >= MINIMUM_EXTRA_CHARS:
                    segment = segments[sources[start]]
                    extra.append(
                        {
                            "heard": heard[start:stop][:80],
                            "start": round(float(segment["start"]), 2),
                            "end": round(float(segment["end"]), 2),
                        }
                    )
                start = stop
            continue
        sentence = owners[min(i1, len(owners) - 1)]
        differences.append(
            {
                "sentence_index": sentence,
                "sentence": script[sentence],
                "expected": expected[max(i1 - 2, 0) : i2 + 2][:80],
                "heard": heard[max(j1 - 2, 0) : j2 + 2][:80],
                "at_seconds": round(at, 2),
            }
        )
    return {
        "ratio": round(matcher.ratio(), 4),
        "differences": differences,
        "extra": extra,
    }


def is_quiet(volume: Optional[float], program_level: Optional[float]) -> bool:
    """A window far below the programme level is unlikely to hold speech."""
    if volume is None:
        return False
    if volume <= SILENCE_MEAN_DB:
        return True
    return (
        program_level is not None
        and volume <= program_level - QUIET_BELOW_PROGRAM_DB
    )


def _window_volume(
    ffmpeg: str, path: Path, start: float, end: float
) -> Optional[float]:
    length = max(end - start, 0.5)
    output = _run(
        ffmpeg,
        [
            "-ss", f"{max(start, 0):.2f}", "-t", f"{length:.2f}",
            "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-",
        ],
    )
    match = re.search(r"mean_volume:\s*(-?[\d.]+|-inf) dB", output)
    if not match:
        return None
    return float("-inf") if match.group(1) == "-inf" else float(match.group(1))


def transcribe(
    settings: Settings,
    ffmpeg: str,
    path: Path,
    work_dir: Path,
    language: str,
) -> Optional[List[Dict[str, Any]]]:
    stt = find_stt(settings)
    model = _stt_model(settings)
    if not stt or not model:
        return None
    wav = work_dir / "audio-16k.wav"
    _run(ffmpeg, ["-y", "-i", str(path), "-vn", "-ar", "16000", "-ac", "1", str(wav)])
    if not wav.is_file():
        return None
    try:
        result = subprocess.run(
            [stt, "-m", str(model), "-l", language, "-np", "-f", str(wav)],
            check=False,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=SUBPROCESS_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        wav.unlink(missing_ok=True)
    segments = parse_transcript(result.stdout)
    (work_dir / "transcript.json").write_text(
        json.dumps(segments, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return segments


def check_narration(
    settings: Settings,
    ffmpeg: str,
    path: Path,
    script: Optional[Sequence[str]],
    segments: Optional[Sequence[Mapping[str, Any]]],
    program_level: Optional[float] = None,
    has_audio: bool = True,
) -> Dict[str, Any]:
    if not script:
        return {"status": "skipped", "reason": "no script was provided"}
    if segments is None and not has_audio:
        return {"status": "skipped", "reason": "the video has no audio stream"}
    if segments is None:
        return {
            "status": "skipped",
            "reason": (
                "speech-to-text is not configured; a person must listen to "
                "the whole narration"
            ),
        }
    result = compare_narration(script, segments)
    extra = []
    for item in result["extra"]:
        volume = _window_volume(ffmpeg, path, item["start"], item["end"])
        quiet = is_quiet(volume, program_level)
        extra.append(
            {
                **item,
                "mean_volume_db": volume,
                "likely_recognizer_artifact": quiet,
            }
        )
    real_extra = [item for item in extra if not item["likely_recognizer_artifact"]]
    return {
        "status": "warn" if result["differences"] or real_extra else "pass",
        "match_ratio": result["ratio"],
        "differences": result["differences"],
        "unscripted_speech": extra,
        "note": (
            "Spelled-out numbers and abbreviations often differ in writing "
            "only. Listen at each at_seconds before resynthesizing. A match "
            "does not prove natural intonation or clean splices."
        ),
    }


def caption_sheet(
    ffmpeg: str,
    path: Path,
    work_dir: Path,
    times: Sequence[float],
    columns: int = 6,
) -> Dict[str, Any]:
    frames_dir = work_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    written: List[float] = []
    for moment in times:
        frame = frames_dir / f"{len(written):03d}.jpg"
        _run(
            ffmpeg,
            [
                "-y", "-ss", f"{moment:.2f}", "-i", str(path),
                "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "3", str(frame),
            ],
        )
        if frame.is_file():
            written.append(round(moment, 2))
    if not written:
        return {"status": "fail", "reason": "no frames could be extracted"}
    rows = (len(written) + columns - 1) // columns
    sheet = work_dir / "caption-sheet.jpg"
    _run(
        ffmpeg,
        [
            "-y", "-framerate", "1", "-start_number", "0",
            "-i", str(frames_dir / "%03d.jpg"),
            "-vf", f"tile={columns}x{rows}", "-frames:v", "1", "-q:v", "3",
            str(sheet),
        ],
    )
    return {
        "status": "review",
        "sheet_path": str(sheet) if sheet.is_file() else None,
        "frames_dir": str(frames_dir),
        "times_seconds": written,
        "columns": columns,
        "note": (
            "Open the sheet and judge clipping, overlap, and whether each "
            "caption matches its screen. Frames read left to right, top to "
            "bottom, in times_seconds order."
        ),
    }


def _sample_times(
    duration: float,
    segments: Optional[Sequence[Mapping[str, Any]]],
    count: int,
) -> List[float]:
    if segments:
        middles = [
            (float(segment["start"]) + float(segment["end"])) / 2
            for segment in segments
        ]
        if len(middles) > count:
            step = len(middles) / count
            middles = [middles[int(index * step)] for index in range(count)]
        return middles
    return [duration * (index + 0.5) / count for index in range(count)]


def load_script(settings: Settings, script_path: str) -> List[str]:
    source = allowed_path(
        Path(script_path),
        (*settings.allowed_guide_roots, *settings.effective_production_roots),
    )
    if not source.is_file():
        raise NotFoundError(f"script file not found: {source}")
    text = source.read_text(encoding="utf-8")
    if source.suffix.lower() == ".json":
        loaded = json.loads(text)
        if isinstance(loaded, dict):
            loaded = [
                item.get("text") if isinstance(item, dict) else item
                for item in loaded.values()
            ]
        if not isinstance(loaded, list) or not all(
            isinstance(item, str) for item in loaded
        ):
            raise ValidationError(
                "script JSON must be a list of sentences or an object whose "
                "values are sentences or have a text field"
            )
        return [item for item in loaded if item.strip()]
    return [line.strip() for line in text.splitlines() if line.strip()]


def check_production(
    settings: Settings,
    *,
    video_path: str,
    script: Optional[Sequence[str]] = None,
    script_path: Optional[str] = None,
    planned_seconds: Optional[float] = None,
    language: str = "auto",
    loudness_target: float = DEFAULT_LOUDNESS_TARGET,
    sample_count: int = 24,
) -> Dict[str, Any]:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise ValidationError("FFmpeg is required for production checks")
    video = allowed_path(
        Path(video_path),
        (*settings.effective_production_roots, *settings.allowed_guide_roots),
    )
    if not video.is_file():
        raise NotFoundError(f"video file not found: {video}")
    if script is not None and script_path is not None:
        raise ValidationError("provide script or script_path, not both")
    if script is not None and not (
        isinstance(script, (list, tuple))
        and all(isinstance(item, str) for item in script)
    ):
        raise ValidationError("script must be a list of sentences")
    if not isinstance(sample_count, int) or not 4 <= sample_count <= 60:
        raise ValidationError("sample_count must be between 4 and 60")
    if not re.match(r"^[a-z]{2,8}$", language):
        raise ValidationError("language must be a short code such as ko or auto")
    sentences = list(script) if script is not None else None
    if script_path is not None:
        sentences = load_script(settings, script_path)

    digest = hashlib.sha256(
        f"{video}:{video.stat().st_mtime_ns}".encode("utf-8")
    ).hexdigest()[:10]
    work_dir = (
        settings.data_root
        / "production-checks"
        / f"{time.strftime('%Y%m%d-%H%M%S')}-{digest}"
    )
    work_dir.mkdir(parents=True, exist_ok=True)

    duration = check_duration(ffmpeg, video, planned_seconds)
    segments = (
        transcribe(settings, ffmpeg, video, work_dir, language)
        if duration.get("audio_seconds")
        else None
    )
    loudness = check_loudness(
        ffmpeg,
        video,
        target=loudness_target,
        tolerance=DEFAULT_LOUDNESS_TOLERANCE,
        true_peak_max=DEFAULT_TRUE_PEAK_MAX,
    )
    checks = {
        "narration": check_narration(
            settings,
            ffmpeg,
            video,
            sentences,
            segments,
            loudness.get("integrated_lufs"),
            bool(duration.get("audio_seconds")),
        ),
        "loudness": loudness,
        "black_frames": check_black(ffmpeg, video),
        "duration": duration,
        "caption_sheet": caption_sheet(
            ffmpeg,
            video,
            work_dir,
            _sample_times(
                float(duration.get("video_seconds") or 0.0),
                segments,
                sample_count,
            ),
        ),
    }
    statuses = [check["status"] for check in checks.values()]
    listen: List[str] = [
        f"{item['at_seconds']}s: expected '{item['expected']}', "
        f"heard '{item['heard']}'"
        for item in checks["narration"].get("differences", [])
    ]
    report = {
        "video_path": str(video),
        "work_dir": str(work_dir),
        "summary": {
            "pass": statuses.count("pass"),
            "warn": statuses.count("warn"),
            "fail": statuses.count("fail"),
            "skipped": statuses.count("skipped"),
            "review": statuses.count("review"),
        },
        "checks": checks,
        "human_listening_required": listen,
        "reminder": (
            "These checks do not judge intonation, pacing, or splice "
            "quality. Tell the user which points still need a person to "
            "listen or look."
        ),
    }
    (work_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return report
