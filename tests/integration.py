"""Black-box checks against disposable Git worktrees. Run after building."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


BIN = Path(__file__).resolve().parents[1] / "bloodflow"
ENV = {k: v for k, v in os.environ.items()
       if not k.startswith(("GIT_", "BLOODFLOW_"))}
ENV.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
           GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
           GIT_AUTHOR_EMAIL="test@example.org", GIT_COMMITTER_EMAIL="test@example.org")


def git(path, *args, **env):
    return subprocess.run(
        ["git", "-C", path, *args], env=ENV | env, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


def init(path, *, commit=True):
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    if commit:
        (path / "file").write_text("initial\n")
        git(path, "add", "file")
        git(path, "commit", "-qm", "initial",
            GIT_COMMITTER_DATE="2020-01-01T00:00:00Z")
    return path


class Scanner(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, status=0, **env):
        result = subprocess.run(
            [BIN, *args], cwd=self.root, env=ENV | env, capture_output=True,
            text=True, timeout=15,
        )
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def rows(self, *args, **env):
        return json.loads(self.cli("--json", *args, **env).stdout)

    def test_discovery(self):
        project = init(self.root / "one project")
        init(project / "nested")
        init(self.root / "vendor" / "lib")
        init(self.root / "skip" / "temp")
        (project / "cycle").symlink_to(self.root)
        linked = self.root / "linked"
        git(project, "worktree", "add", "--detach", str(linked))
        rows = self.rows(".", project, "--exclude", "skip")
        self.assertEqual([r["name"] for r in rows], ["linked", "nested", "one project"])
        self.assertEqual(rows[0]["branch"], "@" + git(linked, "rev-parse", "HEAD")[:8])
        self.assertEqual(self.rows(BLOODFLOW_ROOT=str(linked)), rows[:1])
        self.assertEqual(self.rows("--dirty", linked), [])
        self.assertEqual(self.rows("--dirty"), rows[2:])
        self.assertIn("REPOSITORY", self.cli().stdout)

    def test_dirty_counts_and_no_writes(self):
        repo = init(self.root / 'x "quoted"\n\x1b[31m')
        git(repo, "mv", "file", "renamed")
        (repo / "renamed").write_text("also modified\n")
        subdir = repo / "new"
        subdir.mkdir()
        (subdir / "one\n? fake").touch()
        (subdir / "two").touch()
        index = repo / ".git/index"
        before = index.read_bytes(), index.stat().st_mtime_ns
        rows = self.rows("--dirty", GIT_DIR="/missing")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["path"], str(repo))
        self.assertEqual((rows[0]["changed"], rows[0]["untracked"]), (1, 2))
        self.assertNotIn("\x1b", self.cli().stdout)
        self.assertEqual(before, (index.read_bytes(), index.stat().st_mtime_ns))

    def test_activity_and_diverged_local_upstream(self):
        init(self.root / "a", commit=False)
        init(self.root / "b")
        repo = init(self.root / "c")
        git(repo, "switch", "-qc", "upstream")
        git(repo, "commit", "-qm", "other", "--allow-empty")
        git(repo, "switch", "-q", "main")
        git(repo, "commit", "-qm", "local", "--allow-empty")
        git(repo, "branch", "--set-upstream-to=upstream")
        rows = self.rows("--sort", "activity")
        self.assertEqual(self.rows("--jobs", "1", "--sort", "activity"), rows)
        self.assertEqual([r["name"] for r in rows], ["c", "b", "a"])
        self.assertEqual((rows[0]["ahead"], rows[0]["behind"]), (1, 1))
        self.assertIsNone(rows[1]["ahead"])
        self.assertEqual(rows[1]["last_commit"], 1577836800)
        self.assertIsNone(rows[2]["last_commit"])
        self.assertEqual(self.rows("--stale", "30"), rows[1:2])

    def test_bad_input_and_partial_results(self):
        self.assertIn("Usage: bloodflow", self.cli("--help").stdout)
        self.assertEqual(self.rows(), [])
        error = self.cli("--oops", status=2).stderr
        self.assertTrue(error.startswith("bloodflow:"))
        self.assertIn("--help", error)
        init(self.root / "good")
        (self.root / "bad").mkdir()
        (self.root / "bad/.git").write_text("gitdir: missing")
        result = self.cli("--json", ".", "missing", status=1)
        self.assertEqual([r["name"] for r in json.loads(result.stdout)], ["good"])
        self.assertIn("bad", result.stderr)
        self.assertIn("missing", result.stderr)


if __name__ == "__main__":
    unittest.main()
