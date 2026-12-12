import json
import os
import platform
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from demo_video_mcp.config import Settings
from demo_video_mcp.errors import ConflictError, NotFoundError, ValidationError
from demo_video_mcp.media import find_ffmpeg
from demo_video_mcp.narration import (
    estimate_seconds,
    parse_scenario,
    patch_narration,
    split_narration,
    synthesize_narration,
    validate_production_scenario,
    validate_scenario,
)
from demo_video_mcp.production import create_production_project
from demo_video_mcp.render import get_production_render, render_production


SCENARIO = """# Sample video

Target length: 0:20

## Scene 1. Why it matters

**Narration**
- 1-1: A long page hides the one number people need.
- 1-2: This screen puts that number first.

**Screen**
- Title: the number comes first

## Scene 2. What changes

**Narration**
- 2-1: You check the total before you pay.

## Review

- Notes that are not narration.
"""


def settings_for(root: Path) -> Settings:
    return Settings(
        project_root=Path(__file__).resolve().parents[1],
        data_root=root / "data",
        plugin_dirs=(),
        allowed_guide_roots=(root,),
        allow_file_urls=False,
    )


def tone(ffmpeg: str, path: Path, pattern) -> None:
    """Write tones and silences: pattern is [(kind, seconds), ...]."""
    inputs, labels = [], []
    for index, (kind, seconds) in enumerate(pattern):
        source = (
            f"sine=frequency=440:duration={seconds}"
            if kind == "tone"
            else f"anullsrc=r=44100:cl=mono:d={seconds}"
        )
        inputs += ["-f", "lavfi", "-i", source]
        labels.append(f"[{index}:a]")
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error", *inputs,
            "-filter_complex",
            f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1[o]",
            "-map", "[o]", "-ar", "44100", "-ac", "1", str(path),
        ],
        check=True,
    )


class ScenarioTests(unittest.TestCase):
    def test_parses_scenes_ids_and_target(self):
        parsed = parse_scenario(SCENARIO)
        self.assertEqual(parsed["target_seconds"], 20)
        self.assertEqual(
            [len(scene["sentences"]) for scene in parsed["scenes"]], [2, 1]
        )
        self.assertEqual(parsed["scenes"][1]["sentences"][0]["id"], "2-1")

    def test_valid_scenario_has_hash_and_estimate(self):
        result = validate_scenario(SCENARIO)
        self.assertTrue(result["valid"], result["issues"])
        self.assertEqual(result["sentence_count"], 3)
        self.assertEqual(len(result["script_hash"]), 64)
        self.assertGreater(result["estimated_seconds"], 5)

    def test_hash_changes_with_wording_only(self):
        first = validate_scenario(SCENARIO)["script_hash"]
        reworded = validate_scenario(SCENARIO.replace("first", "up front"))
        notes = validate_scenario(SCENARIO.replace("Notes that", "Notes which"))
        self.assertNotEqual(first, reworded["script_hash"])
        self.assertEqual(first, notes["script_hash"])

    def test_reports_duplicate_decimal_long_and_over_target(self):
        text = SCENARIO.replace("- 2-1:", "- 1-1:").replace(
            "the total", "the 3.5 total"
        )
        text = text.replace(
            "This screen puts that number first.",
            " ".join(["word"] * 40) + ".",
        )
        issues = " ".join(validate_scenario(text)["issues"])
        self.assertIn("used twice", issues)
        self.assertIn("decimal point", issues)
        self.assertIn("split it", issues)
        self.assertIn("exceeds", issues)

    def test_malformed_narration_line_is_reported(self):
        text = SCENARIO.replace("- 1-2: This", "This")
        self.assertIn("line", validate_scenario(text)["issues"][0])

    def test_estimate_uses_characters_for_cjk(self):
        self.assertAlmostEqual(estimate_seconds("가나다라마 바사아자차 카타파하가"), 2.0)
        self.assertAlmostEqual(estimate_seconds("one two three four five"), 2.0)

    def test_no_narration_is_invalid(self):
        self.assertFalse(validate_scenario("# Title\n\ntext\n")["valid"])


class ProjectNarrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.settings = settings_for(self.root)
        created = create_production_project(self.settings, name="sample")
        self.project = Path(created["project_dir"])
        (self.project / "scenario.md").write_text(SCENARIO, encoding="utf-8")
        self.ffmpeg = find_ffmpeg()

    def tearDown(self):
        self.temp.cleanup()

    def test_validation_writes_script_for_scenes(self):
        result = validate_production_scenario(self.settings, project="sample")
        script = json.loads(
            (self.project / "src" / "script.json").read_text(encoding="utf-8")
        )
        self.assertEqual(script["script_hash"], result["script_hash"])
        self.assertEqual(script["scenes"][0]["lines"][1]["id"], "1-2")
        self.assertEqual(script["scenes"][1]["title"], "What changes")
        self.assertFalse(result["providers"]["system"]["paid"])

    def test_unknown_project_and_outside_scenario_are_rejected(self):
        with self.assertRaises(NotFoundError):
            validate_production_scenario(self.settings, project="missing")
        with self.assertRaises(ValidationError):
            validate_production_scenario(
                self.settings, project="sample", scenario_path="/etc/hosts"
            )

    def test_synthesis_rejects_a_changed_script(self):
        if platform.system() != "Darwin" or not self.ffmpeg:
            self.skipTest("system voice needs macOS and FFmpeg")
        result = validate_production_scenario(self.settings, project="sample")
        (self.project / "scenario.md").write_text(
            SCENARIO.replace("first", "up front"), encoding="utf-8"
        )
        with self.assertRaises(ConflictError):
            synthesize_narration(
                self.settings,
                project="sample",
                script_hash=result["script_hash"],
            )
        self.assertFalse((self.project / "public/audio/narration").exists())

    def test_system_voice_writes_audio_and_index(self):
        if platform.system() != "Darwin" or not self.ffmpeg:
            self.skipTest("system voice needs macOS and FFmpeg")
        result = validate_production_scenario(self.settings, project="sample")
        made = synthesize_narration(
            self.settings,
            project="sample",
            script_hash=result["script_hash"],
            sentence_ids=["2-1"],
        )
        self.assertEqual(list(made["sentences"]), ["2-1"])
        self.assertGreater(made["sentences"]["2-1"], 0.5)
        index = json.loads(
            (self.project / "src" / "narration.json").read_text()
        )
        self.assertEqual(index["2-1"]["file"], "audio/narration/2-1.wav")
        self.assertTrue(
            (self.project / "public/audio/narration/2-1.wav").is_file()
        )
        again = synthesize_narration(
            self.settings,
            project="sample",
            script_hash=result["script_hash"],
            sentence_ids=["2-1"],
        )
        self.assertTrue(Path(again["backup_dir"], "2-1.wav").is_file())

    def test_split_cuts_at_the_longest_pauses(self):
        if not self.ffmpeg:
            self.skipTest("FFmpeg is not installed")
        source = self.root / "take.wav"
        tone(
            self.ffmpeg,
            source,
            [
                ("tone", 1.0), ("gap", 0.3), ("tone", 1.0), ("gap", 0.9),
                ("tone", 2.0), ("gap", 0.8), ("tone", 1.5),
            ],
        )
        result = split_narration(
            self.settings,
            project="sample",
            audio_path=str(source),
            sentence_ids=["1-1", "1-2", "2-1"],
            minimum_pause_seconds=0.25,
        )
        self.assertTrue(result["split"])
        self.assertEqual(result["unused_pauses"], 1)
        lengths = result["sentences"]
        self.assertAlmostEqual(lengths["1-1"], 2.45, delta=0.2)
        self.assertAlmostEqual(lengths["1-2"], 2.15, delta=0.2)
        self.assertAlmostEqual(lengths["2-1"], 1.55, delta=0.2)

    def test_split_reports_too_few_pauses_without_writing(self):
        if not self.ffmpeg:
            self.skipTest("FFmpeg is not installed")
        source = self.root / "take.wav"
        tone(self.ffmpeg, source, [("tone", 1.0), ("gap", 0.8), ("tone", 1.0)])
        result = split_narration(
            self.settings,
            project="sample",
            audio_path=str(source),
            sentence_ids=["1-1", "1-2", "2-1"],
        )
        self.assertFalse(result["split"])
        self.assertEqual(len(result["pauses"]), 1)
        self.assertFalse((self.project / "public/audio/narration").exists())

    def test_patch_joins_ranges_and_backs_up(self):
        if not self.ffmpeg:
            self.skipTest("FFmpeg is not installed")
        source = self.root / "take.wav"
        tone(self.ffmpeg, source, [("tone", 2.0), ("gap", 0.8), ("tone", 3.0)])
        split_narration(
            self.settings,
            project="sample",
            audio_path=str(source),
            sentence_ids=["1-1", "1-2"],
        )
        result = patch_narration(
            self.settings,
            project="sample",
            sentence_id="1-1",
            parts=[
                {"sentence_id": "1-1", "start": 0.0, "end": 1.0},
                {"audio_path": str(source), "start": 3.0, "end": 4.5},
            ],
        )
        self.assertAlmostEqual(result["seconds"], 2.5, delta=0.1)
        self.assertTrue(Path(result["backup_dir"], "1-1.wav").is_file())
        index = json.loads(
            (self.project / "src" / "narration.json").read_text()
        )
        self.assertAlmostEqual(index["1-1"]["sec"], 2.5, delta=0.1)
        with self.assertRaises(ValidationError):
            patch_narration(
                self.settings,
                project="sample",
                sentence_id="1-1",
                parts=[{"sentence_id": "1-2", "start": 2.0, "end": 9.0}],
            )

    def test_render_needs_installed_dependencies(self):
        if not shutil.which("npx"):
            self.skipTest("Node.js is not installed")
        with self.assertRaises(ValidationError) as caught:
            render_production(self.settings, project="sample")
        self.assertIn("npm install", str(caught.exception))
        with self.assertRaises(NotFoundError):
            get_production_render(self.settings, render_id="0" * 12)


if __name__ == "__main__":
    unittest.main()
