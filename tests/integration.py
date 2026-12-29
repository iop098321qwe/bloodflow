"""Black-box checks against disposable Git worktrees. Run after building."""

import json
import contextlib
import os
from pathlib import Path
import pty
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import time
import unittest


SOURCE = Path(__file__).resolve().parents[1]
BIN = SOURCE / "bloodflow"
ENV = {k: v for k, v in os.environ.items()
       if not k.startswith(("GIT_", "BLOODFLOW_"))}
ENV.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
           GIT_AUTHOR_NAME="Test", GIT_COMMITTER_NAME="Test",
           GIT_AUTHOR_EMAIL="test@example.org", GIT_COMMITTER_EMAIL="test@example.org")


def git(path, *args, **env):
    return subprocess.run(
        ["git", "-C", path, *args], env=ENV | env, check=True,
        capture_output=True, text=True, timeout=15,
    ).stdout.strip()


def init(path, *, commit=True):
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    if commit:
        (path / "file").write_text("initial\n")
        git(path, "add", "file")
        git(path, "commit", "-qm", "initial",
            GIT_AUTHOR_DATE="2020-01-01T00:00:00Z",
            GIT_COMMITTER_DATE="2020-01-01T00:00:00Z")
    return path


def mixed_checkout(path):
    repo = init(path)
    (repo / "file").write_text("unstaged\n")
    (repo / "staged").touch()
    git(repo, "add", "staged")
    (repo / "untracked").touch()
    return repo


def conflicted_checkout(path):
    repo = init(path)
    git(repo, "branch", "other")
    for branch in ("other", "main"):
        git(repo, "switch", "-q", branch)
        (repo / "file").write_text(branch + "\n")
        git(repo, "commit", "-qam", branch)
    try:
        git(repo, "merge", "other")
    except subprocess.CalledProcessError as err:
        if err.returncode != 1 or git(repo, "status", "--short") != "UU file":
            raise
        return repo
    raise AssertionError("expected merge conflict")


@contextlib.contextmanager
def terminal(rows=16, columns=90):
    master, slave = pty.openpty()
    try:
        termios.tcsetwinsize(slave, (rows, columns))
        yield master, slave
    finally:
        os.close(slave)
        os.close(master)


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

    def one_shot(self, *args, tty_in=True, tty_out=True, status=0):
        # Capture on a live PTY while the process writes, even for long tables.
        with terminal() as (master, slave):
            before = termios.tcgetattr(slave)
            with tempfile.TemporaryFile() as errors, tempfile.TemporaryFile() as out:
                with subprocess.Popen(
                    [BIN, *args], cwd=self.root, env=ENV,
                    stdin=slave if tty_in else subprocess.DEVNULL,
                    stdout=slave if tty_out else out, stderr=errors,
                ) as proc:
                    data = bytearray()
                    deadline = time.monotonic() + 5
                    try:
                        while proc.poll() is None:
                            if time.monotonic() >= deadline:
                                self.fail(f"one-shot command hung: {args}")
                            if select.select([master], [], [], 0.02)[0]:
                                data.extend(os.read(master, 65536))
                        while select.select([master], [], [], 0)[0]:
                            data.extend(os.read(master, 65536))
                    finally:
                        if proc.poll() is None:
                            proc.kill()
                    self.assertEqual(termios.tcgetattr(slave), before)
                    errors.seek(0)
                    stderr = errors.read().decode()
                    self.assertEqual(proc.returncode, status, stderr)
                    out.seek(0)
                    stdout = data.replace(b"\r\n", b"\n") if tty_out else out.read()
                    self.assertNotIn(b"\x1b", stdout)
                    return stdout.decode(), stderr

    def test_one_shot_descriptor_combinations(self):
        init(self.root / "example", commit=False)
        expected = self.cli().stdout
        for stdin in (False, True):
            for stdout in (False, True):
                with self.subTest(stdin=stdin, stdout=stdout):
                    self.assertEqual(self.one_shot(tty_in=stdin, tty_out=stdout),
                                     (expected, ""))

    def test_explicit_table_matches_default_in_pipes_and_terminals(self):
        init(self.root / "clean")
        mixed_checkout(self.root / "dirty")
        (self.root / "empty").mkdir()
        cases = [
            ([], 0), (["empty"], 0), (["clean"], 0), (["--dirty"], 0),
            (["clean", "--stale", "1", "dirty", "--sort", "activity"], 0),
            (["--jobs", "1", "--exclude", "clean"], 0),
            (["dirty", "missing"], 1),
        ]
        for args, status in cases:
            with self.subTest(arguments=args):
                expected = self.cli(*args, status=status)
                actual = self.cli("--cli", *args, status=status)
                streams = (expected.stdout, expected.stderr)
                self.assertEqual((actual.stdout, actual.stderr), streams)
                self.assertEqual(self.one_shot(*args, "--cli", status=status), streams)

    def test_terminal_and_pipe_agree_on_partial_results(self):
        mixed_checkout(self.root / "project")
        for mode in ([], ["--json"]):
            args = [*mode, "--dirty", "project", "missing"]
            captured = self.cli(*args, status=1)
            self.assertIn("project", captured.stdout)
            self.assertNotIn("missing", captured.stdout)
            self.assertIn("missing", captured.stderr)
            self.assertEqual(self.one_shot(*args, status=1),
                             (captured.stdout, captured.stderr))

    def test_explicit_roots_override_environment_with_interleaved_options(self):
        init(self.root / "default")
        init(self.root / "--dirty")
        mixed_checkout(self.root / "work")
        env = {"BLOODFLOW_ROOT": "default"}
        self.assertEqual([r["name"] for r in self.rows(**env)], ["default"])
        args = ["work", "--jobs", "1", "--sort", "name", "--", "--dirty"]
        self.assertEqual([r["name"] for r in self.rows(*args, **env)],
                         ["--dirty", "work"])
        self.assertEqual(self.cli(*args, **env).stdout, self.cli(*args).stdout)

    def test_mixed_and_conflicted_checkouts_preserve_index(self):
        repos = [conflicted_checkout(self.root / "conflict"),
                 mixed_checkout(self.root / "mixed")]
        indexes = [repo / ".git/index" for repo in repos]
        before = [index.read_bytes() for index in indexes]
        rows = self.rows("--dirty")
        self.assertEqual([(r["name"], r["changed"], r["untracked"]) for r in rows],
                         [("conflict", 1, 0), ("mixed", 2, 1)])
        self.assertEqual([index.read_bytes() for index in indexes], before)

    def test_default_table_and_json_contract(self):
        repo = init(self.root / "example", commit=False)
        result = self.cli()
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, (
            "REPOSITORY  BRANCH  CHANGED  UNTRACKED  AHEAD  BEHIND  AGE    PATH\n"
            f"example     main    0        0          -      -       never  {repo}\n"
        ))
        # The default stays a one-shot table even with interactive descriptors.
        self.assertEqual(self.one_shot(), (result.stdout, ""))
        result = self.cli("--json", "--jobs", "32", ".", BLOODFLOW_ROOT="/missing")
        self.assertEqual(result.stderr, "")
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertTrue(result.stdout.endswith("\n"))
        self.assertEqual(json.loads(result.stdout), [{
            "name": "example", "path": str(repo), "branch": "main",
            "changed": 0, "untracked": 0, "ahead": None, "behind": None,
            "last_commit": None,
        }])
        partial = self.cli("--json", ".", "missing", status=1)
        self.assertEqual(partial.stdout, result.stdout)
        self.assertIn("missing", partial.stderr)
        self.assertEqual(self.cli("--dirty").stdout, "No matching repositories.\n")
        self.assertEqual(self.cli("--dirty", "--json").stdout, "[]\n")

    def test_modes_fail_before_git_or_terminal_setup(self):
        init(self.root / "demo")
        wrapper = self.root / "git"
        wrapper.write_text('#!/bin/sh\n: > "$MARKER"\nexit 42\n')
        wrapper.chmod(0o755)
        marker = self.root / "unexpected-scan"
        pairs = [
            ("--cli", "--json"), ("--cli", "--tui"), ("--json", "--tui"),
        ]
        for left, right in pairs:
            for first, last in [(left, right), (right, left)]:
                with self.subTest(first=first, last=last):
                    result = self.cli(first, "demo", "--dirty", last, status=2,
                                      PATH=str(self.root), MARKER=str(marker))
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(result.stderr,
                                     f"bloodflow: choose either {left} or {right}. Try --help.\n")
                    self.assertFalse(marker.exists())

    def test_refresh_needs_dashboard_and_mode_like_roots_are_literal(self):
        for mode in ("--cli", "--json"):
            for args in ([mode, "--refresh", "10"], ["--refresh", "10", mode]):
                result = self.cli(*args, status=2)
                self.assertEqual(result.stdout, "")
                self.assertIn("--refresh requires --tui", result.stderr)
        init(self.root / "--cli")
        self.assertEqual(self.rows("--", "--cli")[0]["name"], "--cli")
        for command in ("--doctor", "--version"):
            for args in ([command, "--cli"], ["--cli", command]):
                self.assertIn("by itself", self.cli(*args, status=2).stderr)

    def test_json_types_escaping_and_local_tracking_counts(self):
        tracked = mixed_checkout(self.root / 'a "好"\\\n\t\x1b')
        git(tracked, "branch", "upstream")
        git(tracked, "branch", "--set-upstream-to=upstream")
        unborn = init(self.root / "b", commit=False)
        expected = [
            dict(name=tracked.name, path=str(tracked), branch="main", changed=2,
                 untracked=1, ahead=0, behind=0, last_commit=1577836800),
            dict(name="b", path=str(unborn), branch="main", changed=0,
                 untracked=0, ahead=None, behind=None, last_commit=None),
        ]
        for workers in ("1", "32"):
            result = self.cli("--jobs", workers, "--json")
            self.assertEqual(result.stderr, "")
            self.assertEqual(result.stdout.count("\n"), 1)
            self.assertTrue(result.stdout.endswith("\n"))
            self.assertNotIn("\x1b", result.stdout)
            rows = json.loads(result.stdout)
            self.assertEqual(rows, expected)
            # Python considers False equal to 0 and True equal to 1.
            for row, reference in zip(rows, expected, strict=True):
                for key, value in row.items():
                    self.assertIs(type(value), type(reference[key]), key)
        self.assertEqual(self.rows("--dirty"), expected[:1])
        self.assertEqual(self.rows("--stale", "0"), expected[:1])

    def test_usage_errors_only_write_stderr(self):
        cases = [
            (["--sort", "recent"], "--sort expects name or activity"),
            (["--jobs", "33"], "--jobs expects 1 to 32"),
            (["--jobs", "18446744073709551616"], "--jobs expects 1 to 32"),
            (["--stale", "-1"], "--stale expects a nonnegative integer"),
            (["--tui", "--refresh", "3601"], "--refresh expects 1 to 3600 seconds"),
            (["--refresh", "5"], "--refresh requires --tui"),
            (["--tui", "--json"], "choose either --json or --tui"),
            (["--exclude"], "--exclude needs a value"),
            (["--unknown\n\x1b"], "unknown option: --unknown??"),
            ([""], "empty root"),
        ]
        for args, message in cases:
            with self.subTest(arguments=args):
                result = self.cli(*args, status=2)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, f"bloodflow: {message}. Try --help.\n")
        result = self.cli("--tui", status=2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "bloodflow: --tui requires an interactive terminal\n")
        self.assertEqual(self.cli("-h").stdout, self.cli("--help").stdout)

    def test_output_failures_exit_one(self):
        reader, writer = os.pipe()
        os.close(reader)
        self.addCleanup(os.close, writer)
        with open("/dev/full", "wb") as full:
            for args in ([], ["--cli"], ["--json"], ["--help"], ["--version"], ["--doctor"]):
                for out in (writer, full):
                    with self.subTest(arguments=args, stdout=out):
                        result = subprocess.run([BIN, *args], cwd=self.root, env=ENV,
                                                stdout=out, stderr=subprocess.PIPE, timeout=4)
                        self.assertEqual(result.returncode, 1, result.stderr)

    def test_help_examples_and_migration(self):
        mixed_checkout(self.root / "example")
        help_text = self.cli("--help", PATH=str(self.root)).stdout
        self.assertIn("Use --cli in scripts", help_text)
        examples = re.findall(r"^  bloodflow (.+)$", help_text, re.M)
        self.assertEqual(len(examples), 3)
        table, structured, dashboard = [line.split() for line in examples]
        self.assertIn("example", self.cli(*table).stdout)
        self.assertEqual(json.loads(self.cli(*structured).stdout), self.rows())
        self.assertEqual(dashboard[:2], ["--tui", "--refresh"])
        _, _, expect, finish = self.dashboard(*dashboard[3:], refresh=int(dashboard[2]))
        expect(b"> example")
        finish()

    def test_version_matches_package_without_git_or_checkout(self):
        manifest = (SOURCE / "src/package.blood").read_text()
        version = re.search(r'^\s*version: "([0-9]+\.[0-9]+\.[0-9]+)"$', manifest, re.M)[1]
        result = self.cli("--version", PATH=str(self.root), BLOODFLOW_ROOT="/missing")
        self.assertEqual(result.stdout, f"bloodflow {version}\n")
        self.assertEqual(result.stderr, "")
        self.assertIn("--version", self.cli("--help").stdout)
        self.assertEqual(self.cli("--version", "--json", status=2).stdout, "")
        init(self.root / "--version")
        self.assertEqual(self.rows("--", "--version")[0]["name"], "--version")

    def test_doctor_checks_required_and_optional_tools_without_scanning(self):
        # A broken checkout must not affect an environment check.
        (self.root / ".git").write_text("broken")
        path = str(self.root)
        self.assertIn("FAIL git: missing on PATH", self.cli("--doctor", PATH=path, status=1).stdout)
        program = self.root / "git"
        program.write_text("#!/bin/sh\nexit 1\n")
        program.chmod(0o755)
        self.assertIn("git --version failed", self.cli("--doctor", PATH=path, status=1).stdout)
        program.write_text("#!/bin/sh\necho wrong-tool\n")
        self.assertIn("unexpected git --version", self.cli("--doctor", PATH=path, status=1).stdout)
        program.write_text("#!/bin/sh\nexec /bin/sleep 30\n")
        self.assertIn("timed out", self.cli("--doctor", PATH=path, status=1).stdout)
        program.unlink()
        program.symlink_to(shutil.which("git"))
        result = self.cli("--doctor", PATH=path, DISPLAY="", WAYLAND_DISPLAY="")
        self.assertIn("no Wayland or X11 display", result.stdout)
        self.assertIn("needed for t and Enter", result.stdout)
        self.assertIn("needed for Enter", result.stdout)
        self.assertIn("wl-copy on Wayland", self.cli(
            "--doctor", PATH=path, WAYLAND_DISPLAY="test").stdout)
        self.assertEqual(result.stderr, "")
        for marker in ("OK   git version", "OK   default root", "WARN tmux",
                       "WARN lazygit", "INFO --tui"):
            self.assertIn(marker, result.stdout)
        bad = self.cli("--doctor", BLOODFLOW_ROOT="missing\x1b\nroot", status=1)
        self.assertIn("FAIL default root: cannot list missing??root", bad.stdout)
        self.assertIn("OK   tmux", bad.stdout)
        self.assertIn("OK   lazygit", bad.stdout)
        self.assertEqual(self.cli("--doctor", "--json", status=2).stdout, "")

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

    def test_discovery_is_stable_across_root_and_worker_order(self):
        first = init(self.root / "a" / "same")
        second = init(self.root / "b" / "same")
        alias = self.root / "link"
        alias.symlink_to(first)
        for directory in ("bad-a", "bad-b"):
            checkout = self.root / directory
            checkout.mkdir()
            (checkout / ".git").write_text("gitdir: gone\n")
        roots = [first, alias, ".", "absent-a", "absent-b", "bad-b", "bad-a"]
        serial = self.cli("--json", "--jobs", "1", *roots, status=1)
        parallel = self.cli("--json", "--jobs", "4", *reversed(roots), status=1)
        self.assertEqual(serial.stdout, parallel.stdout)
        self.assertEqual([r["path"] for r in json.loads(serial.stdout)],
                         [str(first), str(second)])
        self.assertEqual(serial.stderr, parallel.stderr)
        self.assertEqual(len(serial.stderr.splitlines()), 4)

    def test_submodule_and_aliased_roots(self):
        parent = init(self.root / "parent")
        source = init(self.root / "source")
        git(parent, "-c", "protocol.file.allow=always", "submodule", "add",
            "-q", str(source), "child")
        git(parent, "commit", "-qm", "track child")
        child = parent / "child"
        alias = self.root / "alias"
        alias.symlink_to(parent)
        (child / "file").write_text("local changes\n")
        rows = self.rows(parent, alias, child)
        self.assertEqual([(r["path"], r["changed"]) for r in rows],
                         [(str(child), 1), (str(parent), 0)])
        git(child, "commit", "-qam", "advance child")
        self.assertEqual([r["path"] for r in self.rows("--dirty", alias)],
                         [str(parent)])

    def test_unavailable_roots_and_broken_checkout(self):
        repo = init(self.root / "healthy")
        git(repo, "branch", "upstream")
        git(repo, "branch", "--set-upstream-to=upstream")
        git(repo, "branch", "-D", "upstream")
        git(self.root, "init", "--bare", "-q", "bare.git")
        broken = init(self.root / "broken")
        (broken / ".git/HEAD").write_text("invalid\n")
        roots = [".", repo / "file"]
        if os.geteuid():
            denied = self.root / "denied"
            denied.mkdir(mode=0)
            self.addCleanup(denied.chmod, 0o700)
        result = self.cli("--json", *roots, status=1)
        row, = json.loads(result.stdout)
        self.assertEqual(row["name"], "healthy")
        self.assertIsNone(row["ahead"])
        self.assertIsNone(row["behind"])
        self.assertIn("broken", result.stderr)
        self.assertIn("git status (exit 128)", result.stderr)
        self.assertIn(str(repo / "file"), result.stderr)
        if os.geteuid():
            self.assertIn("denied", result.stderr)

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

    def test_unicode_paths_remain_exact_in_json(self):
        name = "春\u202eproject\u2028one\u2069"
        repo = init(self.root / name)
        git(repo, "switch", "-qc", "feature/été")
        row, = self.rows()
        self.assertEqual((row["name"], row["path"]), (name, str(repo)))
        table = self.cli().stdout
        self.assertEqual(len(table.splitlines()), 2)
        self.assertIn("春?project?one?", table)
        _, _, expect, finish = self.dashboard()
        expect("春?project?one?".encode())
        expect(b"1/1", "/été\r".encode())
        finish()

    def test_invalid_utf8_cannot_select_a_replacement_character_sibling(self):
        sibling = init(self.root / "same-\ufffd")
        other = init(self.root / "other")
        invalid = os.fsencode(self.root) + b"/same-\xff"
        os.rename(init(self.root / "temporary"), invalid)
        result = self.cli("--json", invalid, other, status=1)
        self.assertEqual([r["path"] for r in json.loads(result.stdout)], [str(other)])
        self.assertIn("non-UTF-8 root", result.stderr)
        self.assertIn(r"same-\xff", result.stderr.lower())
        result = self.cli("--json", status=1, BLOODFLOW_ROOT=invalid)
        self.assertEqual(result.stdout, "[]\n")
        self.assertIn("FAIL BLOODFLOW_ROOT", self.cli(
            "--doctor", status=1, BLOODFLOW_ROOT=invalid).stdout)
        result = self.cli("--json", ".", status=1)
        self.assertIn("skipping non-UTF-8 directory", result.stderr)
        self.assertEqual([r["path"] for r in json.loads(result.stdout)],
                         [str(other), str(sibling)])
        # Git can still count files whose names cannot be represented in JSON.
        with open(os.fsencode(other) + b"/file-\xff", "wb"):
            pass
        self.assertEqual(self.rows(other, BLOODFLOW_ROOT=invalid)[0]["untracked"], 1)
        self.assertIn("options must use UTF-8", self.cli(b"--\xff", status=2).stderr)
        self.assertIn("UTF-8 value", self.cli("--exclude", b"\xff", status=2).stderr)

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
        _, _, expect, finish = self.dashboard()
        expect(b"Shown: 3 clean  0 dirty  1 ahead  1 behind")
        expect(b"Shown: 0 clean  0 dirty  0 ahead  0 behind", b"d")
        (repo / "new").touch()
        expect(b"Shown: 0 clean  1 dirty  1 ahead  1 behind", b"r")
        expect(b"Shown: 1 clean  0 dirty  0 ahead  0 behind", b"d/b\r")
        finish()

    def test_bad_input_and_partial_results(self):
        self.assertIn("Usage: bloodflow", self.cli("--help").stdout)
        self.assertEqual(self.rows(), [])
        error = self.cli("--oops", status=2).stderr
        self.assertTrue(error.startswith("bloodflow:"))
        self.assertIn("--help", error)
        self.assertIn("terminal", self.cli("--tui", status=2).stderr)
        init(self.root / "good")
        (self.root / "bad").mkdir()
        (self.root / "bad/.git").write_text("gitdir: missing")
        result = self.cli("--json", ".", "missing", status=1)
        self.assertEqual([r["name"] for r in json.loads(result.stdout)], ["good"])
        self.assertIn("bad", result.stderr)
        self.assertIn("missing", result.stderr)

    def test_bad_detached_identity_preserves_neighbors_and_recovers(self):
        healthy = init(self.root / "healthy")
        init(self.root / "other")
        wrapper = self.root / "git"
        wrapper.write_text(
            '#!/bin/sh\n'
            'if [ "${PWD##*/}" = other ]; then\n'
            "    printf '# branch.oid 1234567春\\n# branch.head (detached)\\n'\n"
            '    exit 0\n'
            'fi\n'
            f'exec "{shutil.which("git")}" "$@"\n'
        )
        wrapper.chmod(0o755)
        path = f"{self.root}:{ENV['PATH']}"
        for jobs in ("1", "4"):
            result = self.cli("--json", "--jobs", jobs, status=1, PATH=path)
            self.assertEqual(json.loads(result.stdout), self.rows(healthy))
            self.assertIn("invalid detached HEAD", result.stderr)
            self.assertIn(str(self.root / "other"), result.stderr)
        wrapper.unlink()
        self.assertEqual(len(self.rows(PATH=path)), 2)

    def test_git_error_is_bounded_and_escaped(self):
        init(self.root / "repo")
        wrapper = self.root / "git"
        wrapper.write_text("#!/bin/sh\nprintf 'fatal: \\033[31mfailed" +
                           "春" * 200 + "\\nextra line\\n' >&2\nexit 7\n")
        wrapper.chmod(0o755)
        result = self.cli("--json", status=1, PATH=str(self.root))
        self.assertEqual(json.loads(result.stdout), [])
        self.assertIn("git status (exit 7): fatal: ?[31mfailed", result.stderr)
        self.assertNotIn("extra line", result.stderr)
        self.assertLess(result.stderr.count("春"), 80)
        self.assertNotIn("\x1b", result.stderr)

    def test_table_and_dashboard_with_only_git_on_path(self):
        mixed_checkout(self.root / "demo")
        (self.root / "git").symlink_to(shutil.which("git"))
        env = dict(PATH=str(self.root), HOME=str(self.root),
                   DISPLAY="", WAYLAND_DISPLAY="")
        result = self.cli("--cli", "--dirty", **env)
        self.assertEqual(result.stderr, "")
        self.assertIn("demo", result.stdout)
        self.assertEqual(self.cli(**env).stdout, result.stdout)
        self.assertEqual(self.rows(**env)[0]["name"], "demo")
        _, _, expect, finish = self.dashboard(**env)
        expect(b"> demo")
        expect(b"Cannot find tmux", b"t")
        expect(b"No clipboard", b"y")
        expect(b"> demo", b"r")
        finish()

    def test_missing_dependencies(self):
        init(self.root / "first")
        init(self.root / "second")
        path = str(self.root)
        result = self.cli("--json", status=1, PATH=path)
        self.assertEqual(json.loads(result.stdout), [])
        self.assertEqual(len(result.stderr.splitlines()), 1)
        self.assertIn("Cannot find git on PATH", result.stderr)
        self.assertIn("Usage:", self.cli("--help", PATH=path).stdout)
        (self.root / "git").symlink_to(shutil.which("git"))
        self.assertEqual(len(self.rows(PATH=path)), 2)
        (self.root / "tmux").symlink_to(shutil.which("tmux"))
        _, _, expect, finish = self.dashboard(PATH=path)
        expect(b"2/2")
        expect(b"Cannot find lazygit on PATH", b"\r")
        expect(b"> second", b"j")
        finish()

    def test_stalled_git_is_reaped(self):
        init(self.root / "healthy")
        slow = init(self.root / "slow")
        wrapper = self.root / "git"
        wrapper.write_text(
            '#!/bin/sh\n'
            'if [ "${PWD##*/}" = slow ]; then\n'
            '    echo $$ > ../pid\n'
            '    exec sleep 45\n'
            'fi\n'
            f'exec "{shutil.which("git")}" "$@"\n'
        )
        wrapper.chmod(0o755)
        result = self.cli("--json", status=1, PATH=f"{self.root}:{ENV['PATH']}")
        self.assertEqual([r["name"] for r in json.loads(result.stdout)], ["healthy"])
        self.assertIn(f"git status timed out after 10s in {slow}", result.stderr)
        pid = int((self.root / "pid").read_text())
        self.assertFalse(Path(f"/proc/{pid}").exists())

    def dashboard(self, *args, refresh=3600, **overrides):
        env = {k: v for k, v in ENV.items() if not k.startswith("TMUX")}
        env.update(TERM="xterm-256color", HOME=str(self.root), TMUX_TMPDIR=str(self.root))
        env.update(overrides)
        master, slave = self.enterContext(terminal())
        before = termios.tcgetattr(slave)
        proc = subprocess.Popen([BIN, "--tui", "--refresh", str(refresh), *args], env=env,
                                cwd=self.root, stdin=slave, stdout=slave, stderr=slave)
        self.addCleanup(proc.wait, 3)
        self.addCleanup(proc.kill)

        def expect(marker, keys=b""):
            if keys:
                os.write(master, keys)
            data = b""
            end = time.monotonic() + 4
            while time.monotonic() < end:
                if select.select([master], [], [], max(0, end - time.monotonic()))[0]:
                    data += os.read(master, 65536)
                    if marker in data and b"\x1b[J" in data.split(marker, 1)[1]:
                        return data
            self.fail(f"expected {marker!r}, exit={proc.poll()}, tail={data[-600:]!r}")

        def finish(keys=b"q"):
            if isinstance(keys, signal.Signals):
                proc.send_signal(keys)
                expected = -keys
            else:
                os.write(master, keys)
                expected = 0
            self.assertEqual(proc.wait(timeout=3), expected)
            self.assertEqual(termios.tcgetattr(slave), before)
            output = b""
            while select.select([master], [], [], 0)[0]:
                output += os.read(master, 65536)
            self.assertIn(b"\x1b[?25h", output)
            self.assertIn(b"\x1b[?1049l", output)

        return proc, slave, expect, finish

    def test_terminal_interrupts_restore_cooked_input_and_screen(self):
        for event in (b"\x03", signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            with self.subTest(interrupt=event):
                _, slave, expect, finish = self.dashboard()
                expect(b"BLOODFLOW")
                expect(b"search_", b"/search")
                self.assertFalse(termios.tcgetattr(slave)[3] & termios.ICANON)
                finish(event)

    def private_tmux(self):
        real = shutil.which("tmux")
        env = {k: v for k, v in ENV.items()
               if not k.startswith(("TMUX", "XDG_", "LG_", "LAZYGIT_"))}
        env.update(HOME=str(self.root), TMUX_TMPDIR=str(self.root),
                   SHELL="/bin/sh", TERM="xterm-256color")

        def tmux(*args):
            return subprocess.run([real, *args], cwd=self.root, env=env, timeout=4,
                                  capture_output=True, text=True).stdout.strip()

        self.addCleanup(tmux, "kill-server")
        return tmux

    def test_tmux_indicators_use_checkout_paths_once_per_scan(self):
        first = init(self.root / "one/shared")
        second = init(self.root / "two/shared")
        tmux = self.private_tmux()
        tmux("new-session", "-ds", "arbitrary", "-c", first)
        tmux("new-window", "-dt", "arbitrary:", "-c", second, "-n", "lazygit")
        multiline = self.root / "other\n" / second.relative_to("/")
        multiline.mkdir(parents=True)
        tmux("new-session", "-ds", "multiline", "-c", multiline)
        wrapper = self.root / "tmux"
        wrapper.write_text('#!/bin/sh\necho "$1" >> "$HOME/calls"\n'
                           f'exec "{shutil.which("tmux")}" "$@"\n')
        wrapper.chmod(0o755)
        env = dict(PATH=f"{self.root}:{ENV['PATH']}", HOME=str(self.root))
        calls = self.root / "calls"
        self.assertEqual(len(self.rows(**env)), 2)
        self.assertFalse(calls.exists())
        _, _, expect, finish = self.dashboard(**env)
        expect(b"T > shared")
        view = expect(b"T   shared", b"j")
        self.assertNotIn(b"T > shared", view)
        self.assertNotIn(b"TL", view)
        self.assertEqual(calls.read_text().splitlines(), ["list-panes"])
        tmux("kill-session", "-t", "arbitrary")
        view = expect(b"> shared", b"r")
        self.assertNotIn(b"T   shared", view)
        self.assertEqual(calls.read_text().splitlines(), ["list-panes"] * 2)
        finish()

    def test_failed_launch_only_rolls_back_own_session(self):
        repo = init(self.root / "project")
        real = shutil.which("tmux")
        tmux = self.private_tmux()
        # Keep another session alive so missing sessions are observable.
        tmux("new-session", "-ds", "other")
        wrapper = self.root / "tmux"
        wrapper.write_text(f'#!/bin/sh\n[ "$1" != "$FAIL" ] || exit 1\nexec "{real}" "$@"\n')
        wrapper.chmod(0o755)
        (self.root / "lazygit").write_text("#!/bin/sh\nexec sleep 20\n")
        (self.root / "lazygit").chmod(0o755)
        for action, message in [("new-window", b"Cannot open Lazygit"),
                                ("attach-session", b"attach-session failed")]:
            _, _, expect, finish = self.dashboard(
                repo, PATH=f"{self.root}:{ENV['PATH']}", FAIL=action, SHELL="/bin/sh")
            expect(b"BLOODFLOW")
            expect(message, b"\r")
            self.assertEqual(tmux("list-sessions", "-F", "#{session_name}"), "other")
            finish()
        pane = tmux("new-session", "-dP", "-s", "keep", "-c", repo, "-F", "#{pane_id}")
        self.assertTrue(pane)
        _, _, expect, finish = self.dashboard(
            repo, PATH=f"{self.root}:{ENV['PATH']}", FAIL="new-window")
        expect(b"BLOODFLOW")
        expect(b"Cannot open Lazygit", b"\r")
        self.assertEqual(tmux("list-panes", "-t", "keep", "-F", "#{pane_id}"), pane)
        finish()

    def test_dashboard(self):
        """Keep the dashboard usable even when tmux is missing."""
        init(self.root / "alpha")
        beta = init(self.root / "beta project")
        (beta / "new").touch()
        (self.root / "git").symlink_to(shutil.which("git"))
        _, _, expect, finish = self.dashboard(refresh=1, PATH=str(self.root))
        expect(b"2/2")
        expect(b"> beta project", b"\x1b[B")
        expect(b"1/2   dirty", b"d")
        expect(b"2/2   all", b"d")
        expect(b"1/2", b"/ALPHA\r")
        expect(b"2/2", b"\x1b")
        expect(b"activity", b"s")
        init(self.root / "gamma")
        expect(b"3/3")  # timer, without key input
        expect(b"1/3", b"/beta\r")
        expect(b"Cannot find tmux", b"\r")
        init(self.root / "delta")
        expect(b"1/4", b"r")
        finish()

    def test_resize_preserves_search_and_suppresses_hidden_actions(self):
        init(self.root / "long-project-name")
        proc, slave, expect, finish = self.dashboard()
        expect(b"long-project-name")
        expect(b"long_", b"/long")

        def resize(rows, cols, marker):
            termios.tcsetwinsize(slave, (rows, cols))
            proc.send_signal(signal.SIGWINCH)
            expect(marker)

        resize(6, 32, b"Resize")
        expect(b"Resize", b"x")
        resize(9, 44, "long-pr…".encode())
        resize(20, 100, b"long_")
        resize(5, 32, b"Resize")
        finish()

    def test_shortcuts_restore_selection(self):
        init(self.root / "first")
        init(self.root / "second")
        _, _, expect, finish = self.dashboard()
        expect(b"? help")
        expect(b"Keyboard shortcuts", b"j?")
        expect(b"Keyboard shortcuts", b"\rk")
        view = expect(b"> second", b"?")
        self.assertNotIn(b"Keyboard shortcuts", view)
        finish()

    def test_clipboard_uses_literal_path_and_handles_failures(self):
        init(self.root / "first")
        selected = init(self.root / "春 $(touch wrong) 'quoted'\npath")
        (self.root / "git").symlink_to(shutil.which("git"))
        for name in ("wl-copy", "xclip"):
            program = self.root / name
            program.write_text('#!/bin/sh\n/bin/cat > "$HOME/${0##*/}.input"\n')
            program.chmod(0o755)
        for display, name in [("wayland-test", "wl-copy"), ("", "xclip")]:
            _, _, expect, finish = self.dashboard(PATH=str(self.root),
                                                   WAYLAND_DISPLAY=display, DISPLAY=":test")
            expect(b"BLOODFLOW")
            expect(b"Repository path copied", b"jy")
            self.assertEqual((self.root / f"{name}.input").read_bytes(), os.fsencode(selected))
            self.assertFalse((self.root / "wrong").exists())
            finish()
        (self.root / "xclip").write_text("#!/bin/sh\nexit 9\n")
        _, _, expect, finish = self.dashboard(PATH=str(self.root),
                                               WAYLAND_DISPLAY="", DISPLAY=":test")
        expect(b"BLOODFLOW")
        expect(b"Clipboard tool failed", b"y")
        (self.root / "xclip").write_text("#!/bin/sh\nexec /bin/sleep 30\n")
        expect(b"Clipboard tool failed", b"y")
        (self.root / "xclip").unlink()
        expect(b"No clipboard", b"y")
        expect(b"No matching repositories", b"/yyy\r")
        finish()

    def test_refresh_recovers_selected_checkout(self):
        first = init(self.root / "app-one")
        second = init(self.root / "app-two")
        for repo in (first, second):
            (repo / "untracked").touch()
        init(self.root / "other")
        _, _, expect, finish = self.dashboard()
        expect(b"3/3")
        expect(b"> app-two", b"/app\rdjs")
        (second / ".git/HEAD").rename(second / "saved-head")
        expect(b"git status", b"r")
        (second / "saved-head").rename(second / ".git/HEAD")
        third = init(self.root / "app-before")
        (third / "untracked").touch()
        data = expect(b"> app-two", b"r")
        self.assertIn(b"3/4   dirty   activity", data)
        self.assertIn(b"/ app", data)
        finish()

    def test_refresh_resources(self):
        """Sample one Linux process after completed scans, never mid-scan."""
        count = int(os.environ.get("BLOODFLOW_TEST_REPOS", "5"))
        cycles = int(os.environ.get("BLOODFLOW_TEST_REFRESHES", "12"))
        self.assertGreater(count, 0)
        self.assertGreater(cycles, 0)
        for i in range(count):
            init(self.root / f"repo-{i}")
        marker = self.root / "repo-0/change"
        proc, _, expect, finish = self.dashboard()
        expect(f"{count}/{count}".encode())
        root = Path(f"/proc/{proc.pid}")
        samples = []
        for i in range(cycles + 4):
            # Changing the expected summary keeps a stale frame from passing.
            if marker.exists():
                marker.unlink()
                dirty = 0
            else:
                marker.touch()
                dirty = 1
            expect(f"Shown: {count - dirty} clean  {dirty} dirty".encode(), b"r")
            children = [pid for path in (root / "task").glob("*/children")
                        for pid in path.read_text().split()]
            self.assertEqual(children, [], f"unreaped children on refresh {i + 1}")
            if i < 4:
                continue  # warm up the worker pool and allocator
            status = {line.split(":")[0]: int(line.split()[1])
                      for line in (root / "status").read_text().splitlines()
                      if line.startswith(("VmRSS:", "VmHWM:", "Threads:"))}
            status["fds"] = len(list((root / "fd").iterdir()))
            samples.append(status)
        finish()
        first, last = samples[0], samples[-1]
        peak = max(sample["VmHWM"] for sample in samples)
        for key in ("fds", "Threads"):
            self.assertEqual({sample[key] for sample in samples}, {first[key]}, key)
        # Leave room for allocator variation; this is a regression alarm.
        self.assertLessEqual(last["VmRSS"] - first["VmRSS"], 8192)
        if "BLOODFLOW_TEST_REFRESHES" in os.environ:
            print(f"{cycles} refreshes, {count} repos: scanner RSS "
                  f"{first['VmRSS']} -> {last['VmRSS']} KiB, peak {peak} KiB, "
                  f"{first['fds']} descriptors, {first['Threads']} threads, 0 children")

    def test_tmux_projects(self):
        """Use real clients, with a private socket, HOME and offline Lazygit."""
        first = init(self.root / "one/shared repo")
        second = init(self.root / "春 #{session_name} $HOME 'two'/shared repo;")
        existing = init(self.root / "third repo")
        env = {k: v for k, v in ENV.items()
               if not k.startswith(("TMUX", "XDG_", "LG_", "LAZYGIT_"))}
        env.update(HOME=str(self.root), TMUX_TMPDIR=str(self.root),
                   SHELL="/bin/sh", TERM="xterm-256color")
        config = self.root / ".config/lazygit/config.yml"
        config.parent.mkdir(parents=True)
        config.write_text("disableStartupPopups: true\ngit:\n  autoFetch: false\n"
                          "update:\n  method: never\n")
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        termios.tcsetwinsize(slave, (25, 110))

        def tmux(*args, check=True):
            return subprocess.run(
                ["tmux", *args], env=env, cwd=self.root, check=check,
                capture_output=True, text=True, timeout=3,
            ).stdout.strip()

        def start(*args, **overrides):
            proc = subprocess.Popen(args, env=env | overrides, cwd=self.root,
                                    stdin=slave, stdout=slave, stderr=slave)
            self.addCleanup(proc.wait, 3)
            self.addCleanup(proc.kill)
            return proc

        def wait_for(marker):
            end = time.monotonic() + 6
            data = b""
            while time.monotonic() < end:
                if select.select([master], [], [], 0.1)[0]:
                    data += os.read(master, 65536)
                    if marker in data:
                        return
            self.fail(f"expected {marker!r}: {data[-500:]!r}")

        def focused(path, command="lazygit"):
            end = time.monotonic() + 6
            while time.monotonic() < end:
                if select.select([master], [], [], 0.05)[0]:
                    os.read(master, 65536)
                client = tmux("list-clients", "-F", "#{session_name} #{pane_id} "
                              "#{pane_current_command} #{pane_current_path}", check=False)
                if client.endswith(f" {command} {path}"):
                    return client.split(" ", 2)[:2]
            self.fail(f"expected focused {command} in {path}, got {client!r}")

        def stop_server():
            # kill-server returns before Lazygit finishes writing its state.
            # Wait for the isolated panes before removing their temporary HOME.
            pids = tmux("list-panes", "-a", "-F", "#{pane_pid}", check=False)
            handles = []
            try:
                for pid in pids.splitlines():
                    try:
                        handles.append(os.pidfd_open(int(pid)))
                    except ProcessLookupError:
                        pass
                tmux("kill-server", check=False)
                deadline = time.monotonic() + 5
                pending = set(handles)
                while pending:
                    done, _, _ = select.select(list(pending), [], [],
                                               max(0, deadline - time.monotonic()))
                    self.assertTrue(done, "tmux panes did not exit")
                    pending.difference_update(done)
            finally:
                for fd in handles:
                    os.close(fd)

        # Start outside tmux with no server. Detaching must resume BloodFlow.
        self.addCleanup(stop_server)
        standalone = start(BIN, "--tui", first)
        wait_for(b"BLOODFLOW")
        os.write(master, b"\r")
        session, pane = focused(first)
        self.assertEqual(session, "shared-repo")
        windows = tmux("list-windows", "-t", session, "-F",
                       "#{window_name} #{pane_current_path}")
        self.assertEqual(windows.splitlines(), [f"terminal {first}", f"lazygit {first}"])
        tmux("detach-client", "-s", session)
        wait_for(b"TL> shared repo")
        os.write(master, b"q")
        self.assertEqual(standalone.wait(timeout=3), 0)

        # The terminal shortcut only needs Git and tmux. Start one shell and
        # reuse it on the next visit, even when another window is busy.
        terminal = init(self.root / "shell only")
        for binary in ("git", "tmux"):
            (self.root / binary).symlink_to(shutil.which(binary))
        standalone = start(BIN, "--tui", terminal, PATH=str(self.root))
        wait_for(b"BLOODFLOW")
        os.write(master, b"t")
        shell_name, shell_id = focused(terminal, "sh")
        self.assertEqual(shell_name, "shell-only")
        self.assertEqual(tmux("list-panes", "-s", "-t", shell_name, "-F", "#{pane_id}"), shell_id)
        tmux("detach-client", "-s", shell_name)
        wait_for(b"BLOODFLOW")
        tmux("respawn-pane", "-k", "-t", shell_id, "-c", terminal, "--", "/bin/sleep", "60")
        os.write(master, b"t")
        new_shell = focused(terminal, "sh")
        self.assertEqual(new_shell[0], shell_name)
        self.assertNotEqual(new_shell[1], shell_id)
        tmux("detach-client", "-s", shell_name)
        wait_for(b"BLOODFLOW")
        os.write(master, b"t")
        self.assertEqual(focused(terminal, "sh"), new_shell)
        self.assertEqual(tmux("display-message", "-p", "-t", shell_id,
                              "#{pane_current_command}"), "sleep")
        tmux("detach-client", "-s", shell_name)
        wait_for(b"BLOODFLOW")
        os.write(master, b"q")
        self.assertEqual(standalone.wait(timeout=3), 0)

        # A manually named project session can have a shell named "lazygit".
        # Keep that process running and create exactly one real Lazygit window.
        shell = tmux("new-session", "-dP", "-s", "manual", "-c", existing,
                     "-n", "lazygit", "-F", "#{pane_id}")
        original = tmux("display-message", "-p", "-t", shell, "#{pane_pid}")
        standalone = start(BIN, "--tui", existing)
        wait_for(b"T > third repo")
        os.write(master, b"\r")
        manual, git_pane = focused(existing)
        self.assertEqual(manual, "manual")
        self.assertEqual(tmux("display-message", "-p", "-t", shell, "#{pane_pid}"), original)
        self.assertEqual(len(tmux("list-windows", "-t", "manual").splitlines()), 2)
        tmux("detach-client", "-s", "manual")
        wait_for(b"TL> third repo")
        tmux("kill-pane", "-t", git_pane)
        os.write(master, b"r")
        wait_for(b"T > third repo")
        os.write(master, b"q")
        self.assertEqual(standalone.wait(timeout=3), 0)

        # Launch from a real tmux client; focus an existing pane, then a namesake.
        tmux("select-window", "-t", f"{session}:terminal")
        # Let BloodFlow discover the semicolon; tmux would parse it here.
        start("tmux", "new-session", "-s", "dashboard", "--",
              BIN, "--tui", first, second.parent)
        wait_for(b"BLOODFLOW")
        os.write(master, b"\r")
        self.assertEqual(focused(first), [session, pane])
        self.assertEqual(tmux("list-windows", "-t", session, "-F", "#{window_id}").count("@"), 2)
        tmux("switch-client", "-t", "dashboard")
        wait_for(b"BLOODFLOW")
        os.write(master, b"t")
        self.assertEqual(focused(first, "sh")[0], session)
        self.assertEqual(tmux("list-windows", "-t", session, "-F", "#{window_id}").count("@"), 2)
        tmux("switch-client", "-t", "dashboard")
        wait_for(b"BLOODFLOW")
        os.write(master, b"j\r")
        other, _ = focused(second)
        self.assertNotEqual(session, other)
        self.assertEqual(tmux("display-message", "-p", "-t", pane,
                              "#{pane_current_command}"), "lazygit")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--binary"]:
        if len(sys.argv) < 3:
            raise SystemExit("--binary needs a path to a trusted executable")
        BIN = Path(sys.argv[2]).resolve(strict=True)
        del sys.argv[1:3]
    unittest.main()
