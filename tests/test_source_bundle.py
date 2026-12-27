import tempfile
import unittest
from pathlib import Path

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
