from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from demo_video_mcp import production
from demo_video_mcp.config import Settings
from demo_video_mcp.errors import ConflictError, ValidationError
from demo_video_mcp.media import find_ffmpeg


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def make_settings(root: Path) -> Settings:
    return Settings(
        project_root=PROJECT_ROOT,
        data_root=root / "data",
        plugin_dirs=(PROJECT_ROOT / "plugins",),
        allowed_guide_roots=(root,),
        allow_file_urls=False,
    )


class TranscriptTests(unittest.TestCase):
    def test_parses_timestamped_lines(self):
        output = (
            "\n[00:00:01.000 --> 00:00:03.500]   첫 문장입니다.\n"
            "noise line\n"
            "[00:01:00.000 --> 00:01:02.000]  둘째 문장입니다.\n"
        )
        segments = production.parse_transcript(output)
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0]["start"], 1.0)
        self.assertEqual(segments[1]["end"], 62.0)
        self.assertEqual(segments[1]["text"], "둘째 문장입니다.")

    def test_matching_narration_has_no_differences(self):
        script = ["알림이 뜨면 바로 확인합니다.", "기록은 자동으로 남습니다."]
        segments = [
            {"start": 0.0, "end": 3.0, "text": "알림이 뜨면, 바로 확인합니다"},
            {"start": 3.5, "end": 6.0, "text": "기록은 자동으로 남습니다."},
        ]
        result = production.compare_narration(script, segments)
        self.assertEqual(result["differences"], [])
        self.assertEqual(result["extra"], [])
        self.assertEqual(result["ratio"], 1.0)

    def test_reports_wrong_word_with_sentence_and_time(self):
        script = ["첫 문장입니다.", "위험한 후보는 보류합니다."]
        segments = [
            {"start": 0.0, "end": 2.0, "text": "첫 문장입니다."},
            {"start": 10.0, "end": 14.0, "text": "위험한 후보는 보유합니다."},
        ]
        result = production.compare_narration(script, segments)
        self.assertEqual(len(result["differences"]), 1)
        difference = result["differences"][0]
        self.assertEqual(difference["sentence_index"], 1)
        self.assertIn("류", difference["expected"])
        self.assertIn("유", difference["heard"])
        self.assertGreaterEqual(difference["at_seconds"], 10.0)
        self.assertLessEqual(difference["at_seconds"], 14.0)

    def test_reports_unscripted_segment_separately(self):
        script = ["기록은 자동으로 남습니다."]
        segments = [
            {"start": 0.0, "end": 3.0, "text": "기록은 자동으로 남습니다."},
            {"start": 3.0, "end": 4.0, "text": "감사합니다."},
        ]
        result = production.compare_narration(script, segments)
        self.assertEqual(result["differences"], [])
        self.assertEqual(len(result["extra"]), 1)
        self.assertEqual(result["extra"][0]["start"], 3.0)
        self.assertEqual(result["extra"][0]["end"], 4.0)

    def test_quiet_window_is_judged_against_programme_level(self):
        self.assertTrue(production.is_quiet(-58.9, None))
        self.assertTrue(production.is_quiet(-40.2, -16.1))
        self.assertFalse(production.is_quiet(-20.0, -16.1))
        self.assertFalse(production.is_quiet(-40.2, None))
        self.assertFalse(production.is_quiet(None, -16.1))


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.settings = make_settings(self.root)

    def test_status_reports_tools_without_raising(self):
        status = production.production_runtime_status(self.settings)
        self.assertIn("ready", status)
        self.assertIn("narration_check", status["ready"])
        self.assertFalse(status["tools"]["speech_to_text"]["model_found"])

    def test_rejects_unsafe_project_name(self):
        for name in ("../escape", "Has Space", "", "UPPER"):
            with self.assertRaises(ValidationError):
                production.create_production_project(
                    self.settings, name=name
                )

    def test_creates_project_and_merges_theme(self):
        theme = self.root / "theme.json"
        theme.write_text(
            json.dumps({"brand": "Acme", "colors": {"brand": "#123456"}}),
            encoding="utf-8",
        )
        result = production.create_production_project(
            self.settings,
            name="sample-video",
            theme_path=str(theme),
        )
        project = Path(result["project_dir"])
        self.assertTrue((project / "package.json").is_file())
        self.assertFalse((project / "node_modules").exists())
        merged = json.loads(
            (project / "src" / "theme.json").read_text(encoding="utf-8")
        )
        self.assertEqual(merged["brand"], "Acme")
        self.assertEqual(merged["colors"]["brand"], "#123456")
        self.assertIn("fps", merged)
        with self.assertRaises(ConflictError):
            production.create_production_project(
                self.settings, name="sample-video"
            )

    def test_theme_outside_allowed_roots_is_rejected(self):
        with tempfile.TemporaryDirectory() as other:
            outside = Path(other) / "theme.json"
            outside.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValidationError):
                production.create_production_project(
                    self.settings,
                    name="blocked",
                    theme_path=str(outside),
                )


@unittest.skipUnless(find_ffmpeg(), "FFmpeg is required")
class CheckTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.settings = make_settings(self.root)
        self.video = self.root / "sample.mp4"
        subprocess.run(
            [
                find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=c=black:s=320x180:d=1",
                "-f", "lavfi", "-i", "testsrc=s=320x180:d=3",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
                "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
                "-map", "[v]", "-map", "2:a", "-r", "10",
                "-pix_fmt", "yuv420p", str(self.video),
            ],
            check=True,
        )

    def test_checks_measure_a_generated_video(self):
        report = production.check_production(
            self.settings,
            video_path=str(self.video),
            planned_seconds=10,
            sample_count=4,
        )
        checks = report["checks"]
        self.assertEqual(checks["narration"]["status"], "skipped")
        self.assertIn(checks["loudness"]["status"], {"pass", "warn"})
        self.assertIn("integrated_lufs", checks["loudness"])
        self.assertEqual(checks["black_frames"]["status"], "warn")
        self.assertLess(checks["black_frames"]["intervals"][0]["start"], 0.2)
        self.assertEqual(checks["duration"]["status"], "warn")
        self.assertAlmostEqual(
            checks["duration"]["video_seconds"], 4.0, delta=0.3
        )
        sheet = Path(checks["caption_sheet"]["sheet_path"])
        self.assertTrue(sheet.is_file())
        self.assertEqual(len(checks["caption_sheet"]["times_seconds"]), 4)
        self.assertTrue((Path(report["work_dir"]) / "report.json").is_file())

    def test_video_outside_allowed_roots_is_rejected(self):
        with tempfile.TemporaryDirectory() as other:
            outside = Path(other) / "x.mp4"
            outside.write_bytes(b"")
            with self.assertRaises(ValidationError):
                production.check_production(
                    self.settings, video_path=str(outside)
                )

    def test_rejects_script_and_script_path_together(self):
        with self.assertRaises(ValidationError):
            production.check_production(
                self.settings,
                video_path=str(self.video),
                script=["a"],
                script_path=str(self.root / "s.txt"),
            )


if __name__ == "__main__":
    unittest.main()
