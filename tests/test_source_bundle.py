import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools.build_artifact_bundle import include_source


class SourceBundleTests(unittest.TestCase):
    def test_only_distributable_configuration_is_included(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (".env.example", "requirements-flower.txt", "docs/installation.md"):
                self.assertTrue(include_source(root / name, root), name)
            for name in (".env", ".env.local", "a.key", "b.pem", ".venv/bin/python",
                         "venv/bin/python", "network/secrets/key", "ml/cache/model"):
                self.assertFalse(include_source(root / name, root), name)
            alias = root / "alias"
            alias.symlink_to(root / ".env")
            self.assertFalse(include_source(alias, root))


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.run = self.root / "results/runs/demo_core"
        self.run.mkdir(parents=True)
        self.report = self.run / "REPORT.md"
        self.report.write_text("first")
        self.release = self.root / "artifacts/demo.paper"

    def build(self):
        script = Path(__file__).resolve().parents[1] / "tools/build_artifact_bundle.py"
        subprocess.run(
            [sys.executable, str(script), "--root", str(self.root),
             "--base-run-id", "demo", "--suite", "paper",
             "--release-dir", str(self.release)],
            check=True, capture_output=True, text=True,
        )

    def test_resume_uses_current_measurements_and_drops_retired_reports(self):
        previous = shutil.make_archive(str(self.run), "zip", root_dir=self.run)
        self.build()
        self.report.unlink()
        (self.run / "values.csv").write_text("second")
        self.build()
        with ZipFile(previous) as original:
            self.assertEqual(original.read("REPORT.md"), b"first")
        with ZipFile(self.release / "experiment-bundles/demo_core.zip") as current:
            self.assertEqual(current.read("values.csv"), b"second")
            self.assertNotIn("REPORT.md", current.namelist())
        with ZipFile(str(self.release) + ".zip") as archive:
            self.assertFalse(any(name.endswith("/REPORT.md") for name in archive.namelist()))

    def test_first_and_repeated_builds_cover_every_published_file(self):
        (self.release / "logs").mkdir(parents=True)
        (self.release / "logs/run.log").write_text("completed")
        for value in ("first", "second"):
            self.report.write_text(value)
            self.build()
            with ZipFile(str(self.release) + ".zip") as archive:
                files = {name.split("/", 1)[1]: archive.read(name) for name in archive.namelist()}
            checksums = files.pop("SHA256SUMS").decode().splitlines()
            self.assertIn("ARTIFACT_INDEX.json", files)
            self.assertIn("ARTIFACT_INDEX.md", files)
            self.assertIn("logs/run.log", files)
            self.assertEqual(checksums, [
                f"{hashlib.sha256(files[name]).hexdigest()}  {name}" for name in sorted(files)
            ])
            for name, data in files.items():
                self.assertEqual((self.release / name).read_bytes(), data)

    def test_similar_campaign_id_is_excluded(self):
        (self.run.parent / "demo2_core").mkdir()
        self.build()
        with ZipFile(str(self.release) + ".zip") as archive:
            bundles = [n for n in archive.namelist() if "/experiment-bundles/" in n]
            self.assertEqual(bundles, ["demo.paper/experiment-bundles/demo_core.zip"])
