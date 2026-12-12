import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from demo_video_mcp.config import Settings
from demo_video_mcp.errors import ConflictError, NotFoundError, ValidationError
from demo_video_mcp.footage import import_production_footage
from demo_video_mcp.media import find_ffmpeg
from demo_video_mcp.production import create_production_project
from demo_video_mcp.storage import JobStore


def write_video(ffmpeg: str, path: Path, seconds: int = 3) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            ffmpeg, "-y", "-loglevel", "error", "-f", "lavfi", "-i",
            f"testsrc=size=640x360:rate=24:duration={seconds}",
            "-pix_fmt", "yuv420p", str(path),
        ],
        check=True,
    )


@unittest.skipUnless(find_ffmpeg(), "FFmpeg is not installed")
class FootageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.settings = Settings(
            project_root=Path(__file__).resolve().parents[1],
            data_root=self.root / "data",
            plugin_dirs=(),
            allowed_guide_roots=(self.root / "allowed",),
            allow_file_urls=False,
        )
        self.store = JobStore(self.settings.data_root)
        created = create_production_project(self.settings, name="sample")
        self.project = Path(created["project_dir"])
        self.ffmpeg = find_ffmpeg()

    def tearDown(self):
        self.temp.cleanup()

    def make_job(self, state: str) -> str:
        job_id = "a" * 32
        folder = self.store.job_dir(job_id)
        write_video(self.ffmpeg, folder / "artifacts" / "video.mp4")
        (folder / "status.json").write_text(
            json.dumps({"job_id": job_id, "state": state}), encoding="utf-8"
        )
        (folder / "manifest.json").write_text(
            json.dumps(
                {
                    "steps": [
                        {"step_id": "b00-s00", "video_start_ms": 400},
                        {"step_id": "b00-s01", "video_start_ms": 1850},
                        {"step_id": "b00-s02", "video_start_ms": None},
                    ]
                }
            ),
            encoding="utf-8",
        )
        return job_id

    def clips(self):
        return json.loads(
            (self.project / "src" / "clips.json").read_text(encoding="utf-8")
        )["clips"]

    def test_job_video_becomes_a_clip_with_step_marks(self):
        job_id = self.make_job("SUCCEEDED")
        result = import_production_footage(
            self.settings, self.store,
            project="sample", name="order-flow", job_id=job_id,
        )
        self.assertTrue(
            (self.project / "public/capture/order-flow.mp4").is_file()
        )
        self.assertEqual((result["width"], result["height"]), (640, 360))
        self.assertAlmostEqual(result["seconds"], 3.0, delta=0.2)
        self.assertEqual(
            self.clips()["order-flow"]["marks"],
            [
                {"name": "b00-s00", "sec": 0.4},
                {"name": "b00-s01", "sec": 1.85},
            ],
        )

    def test_unfinished_job_is_rejected(self):
        job_id = self.make_job("NEEDS_USER")
        with self.assertRaises(ConflictError):
            import_production_footage(
                self.settings, self.store,
                project="sample", name="order-flow", job_id=job_id,
            )
        self.assertEqual(self.clips(), {})

    def test_file_import_keeps_other_clips_and_guards_overwrite(self):
        source = self.root / "allowed" / "take.mp4"
        write_video(self.ffmpeg, source, seconds=2)
        for name in ("first", "second"):
            import_production_footage(
                self.settings, self.store,
                project="sample", name=name, video_path=str(source),
            )
        self.assertEqual(sorted(self.clips()), ["first", "second"])
        self.assertEqual(self.clips()["first"]["marks"], [])
        with self.assertRaises(ConflictError):
            import_production_footage(
                self.settings, self.store,
                project="sample", name="first", video_path=str(source),
            )
        import_production_footage(
            self.settings, self.store,
            project="sample", name="first", video_path=str(source),
            replace=True,
        )

    def test_bad_arguments_are_rejected(self):
        outside = self.root / "elsewhere" / "take.mp4"
        write_video(self.ffmpeg, outside, seconds=1)
        cases = [
            {"name": "ok", "video_path": str(outside)},
            {"name": "Bad Name", "video_path": str(outside)},
            {"name": "ok"},
            {"name": "ok", "job_id": "b" * 32, "video_path": str(outside)},
        ]
        for case in cases:
            with self.assertRaises((ValidationError, NotFoundError)):
                import_production_footage(
                    self.settings, self.store, project="sample", **case
                )


if __name__ == "__main__":
    unittest.main()
