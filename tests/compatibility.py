"""Compare one-shot behavior against a trusted, previously released binary."""

import argparse
from pathlib import Path
import subprocess
import tempfile

from integration import BIN, ENV, git, init, mixed_checkout


def compare(previous, candidate):
    if previous.samefile(candidate):
        raise ValueError("provide distinct reference and candidate executables")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "empty").mkdir()
        clean = init(root / "clean")
        git(clean, "switch", "--detach", "-q")
        mixed_checkout(root / "work space")
        init(root / "日本語", commit=False)
        alias = root / "alias"
        alias.symlink_to(clean)
        env = ENV | {"HOME": directory, "XDG_CONFIG_HOME": directory}

        def capture(binary, args):
            result = subprocess.run(
                [binary, *args], cwd=root, env=env, timeout=15,
                stdin=subprocess.DEVNULL, capture_output=True,
            )
            return result.returncode, result.stdout, result.stderr

        cases = [
            ([], 0), (["empty"], 0), (["--dirty"], 0),
            (["--stale", "1"], 0), (["--exclude", "clean"], 0),
            (["--sort", "activity", "--jobs", "1"], 0),
            (["clean", ".", "alias", "--jobs", "4"], 0),
            (["work space", "missing"], 1), (["--jobs", "0"], 2),
        ]
        count = 0
        for args, status in cases:
            for old, new in [([], []), ([], ["--cli"]), (["--json"], ["--json"])]:
                expected = capture(previous, old + args)
                actual = capture(candidate, new + args)
                if expected[0] != status or actual != expected:
                    raise AssertionError(
                        f"{new + args}: expected status {status}\n"
                        f"reference: {expected!r}\ncandidate: {actual!r}"
                    )
                count += 1
        print(f"Passed {count} one-shot compatibility comparisons")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("candidate", type=Path, nargs="?", default=BIN)
    options = parser.parse_args()
    compare(options.previous.resolve(strict=True), options.candidate.resolve(strict=True))
