"""Exercise both profiles without a daemon, downloaded images or training."""
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts/experiment.sh"
GROUPS = {"recovery": "paired", "cascade": "cascade", "network": "wan",
          "stress": "stress", "flower": "flower", "scalability": "scale"}
REFERENCE = {"monitoring": "WATCHER_ROUNDS=2", "congestion": "CONTENTION_ROUNDS=1",
             "baselines": "COMPETITOR_CLEAN_ROUNDS=1", "commitments": "ROOT_ONLY_ROUNDS=1"}


class ExperimentCLI(unittest.TestCase):
    def plan(self, name, profile):
        result = subprocess.run(["bash", ENTRY, name, profile, "plan"], cwd=ROOT.parent,
                                capture_output=True, check=True, text=True)
        args = shlex.split(result.stdout)
        script = ROOT / args[args.index("bash") + 1]
        self.assertTrue(script.is_file(), script)
        return args

    def test_group_mapping(self):
        for name, group in GROUPS.items():
            for profile, mode in (("smoke", "smoke"), ("full", "run")):
                with self.subTest(name=name, profile=profile):
                    self.assertEqual(self.plan(name, profile)[-2:], [mode, group])

    def test_reference_profiles(self):
        for name, setting in REFERENCE.items():
            with self.subTest(name=name):
                smoke = self.plan(name, "smoke")
                full = self.plan(name, "full")
                self.assertEqual(smoke[-1], full[-1])
                self.assertIn(setting, smoke)
                self.assertNotIn(setting, full)

    def test_invalid_requests_fail_before_execution(self):
        for args in ([], ["unknown"], ["network", "typo"], ["flower", "full", "typo"]):
            result = subprocess.run(["bash", ENTRY, *args], capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_execution_preserves_child_status(self):
        # Intercept the child bash only. The real dispatcher must propagate its error.
        with tempfile.TemporaryDirectory() as tmp:
            child = Path(tmp) / "bash"
            child.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\nexit 31\n')
            child.chmod(0o755)
            for name in [*GROUPS, *REFERENCE]:
                args = self.plan(name, "smoke")
                result = subprocess.run(["/bin/bash", ENTRY, name, "smoke"], text=True,
                                        env=dict(os.environ, PATH=tmp + ":" + os.environ["PATH"]),
                                        capture_output=True)
                self.assertEqual(result.returncode, 31, result.stderr)
                self.assertEqual(result.stdout.splitlines(), args[args.index("bash")+1:])

    def test_make_interface(self):
        for name in [*GROUPS, *REFERENCE]:
            for profile in ("smoke", "full"):
                command = ["make", "--no-print-directory", "-s", "plan", "NAME="+name]
                if profile == "full":
                    command.append("PROFILE=full")
                output = subprocess.check_output(command, cwd=ROOT, text=True,
                                                env={k:v for k,v in os.environ.items()
                                                     if k not in ("PROFILE", "MAKEFLAGS", "MAKEOVERRIDES")})
                self.assertEqual(shlex.split(output), self.plan(name, profile))

    def test_compatibility_entry_points(self):
        wrappers = sorted(ROOT.glob("run_*.sh")) + sorted((ROOT / "review").glob("*.sh"))
        destinations = set()
        with tempfile.TemporaryDirectory() as tmp:
            child = Path(tmp) / "bash"
            child.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\nexit 31\n')
            child.chmod(0o755)
            for wrapper in wrappers:
                result = subprocess.run(["/bin/bash", wrapper, "smoke", "a b"], cwd=tmp,
                                        capture_output=True, text=True, timeout=5,
                                        env=dict(os.environ, PATH=tmp + ":" + os.environ["PATH"]))
                self.assertEqual(result.returncode, 31, wrapper)
                path, *args = result.stdout.splitlines()
                self.assertEqual(args, ["smoke", "a b"])
                self.assertTrue(Path(path).is_file(), path)
                destinations.add(Path(path).resolve())
        self.assertEqual(destinations, set((ROOT / "scripts").glob("*/*.sh")))
