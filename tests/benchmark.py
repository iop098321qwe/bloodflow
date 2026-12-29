"""Measure sequential and concurrent scans of identical local Git repositories."""

import argparse
import json
from pathlib import Path
import statistics
import subprocess
import tempfile
import time

from integration import BIN, ENV, init


def measure(root, jobs):
    # A file avoids pipe backpressure while sampling the scanner (not Git).
    with tempfile.TemporaryFile() as out:
        start = time.perf_counter()
        with subprocess.Popen([BIN, "--json", "--jobs", str(jobs), root],
                              env=ENV, stdout=out) as proc:
            peak = 0
            status = Path(f"/proc/{proc.pid}/status")
            while proc.poll() is None:
                if time.perf_counter() - start > 180:
                    proc.kill()
                    raise SystemExit(f"jobs={jobs} scan exceeded 180 seconds")
                try:
                    for line in status.read_text().splitlines():
                        if line.startswith("VmHWM:"):
                            peak = max(peak, int(line.split()[1]))
                except FileNotFoundError:
                    break
                try:
                    proc.wait(timeout=0.005)
                except subprocess.TimeoutExpired:
                    pass
            proc.wait()
            elapsed = time.perf_counter() - start
            if proc.returncode:
                raise SystemExit(f"scan failed: {proc.returncode}")
        out.seek(0)
        return json.load(out), elapsed, peak


def benchmark(count, runs):
    with tempfile.TemporaryDirectory() as tmp:
        paths = sorted(str(init(Path(tmp) / f"repo-{i:04}").resolve()) for i in range(count))
        times = {1: [], 4: []}
        peaks = {1: [], 4: []}
        reference = None
        # Alternate which configuration runs first on the same checkouts.
        for attempt in range(runs):
            for jobs in ((1, 4) if attempt % 2 == 0 else (4, 1)):
                rows, elapsed, peak = measure(tmp, jobs)
                if [repo["path"] for repo in rows] != paths:
                    raise SystemExit(f"jobs={jobs}: missing, duplicate or unordered paths")
                if reference is not None and rows != reference:
                    raise SystemExit(f"jobs={jobs}: inconsistent JSON rows")
                reference = rows
                times[jobs].append(elapsed)
                peaks[jobs].append(peak)
        medians = {jobs: statistics.median(samples) for jobs, samples in times.items()}
        for jobs, median in medians.items():
            print(f"repos={count}, jobs={jobs}, runs={runs}: median {median:.3f}s,"
                  f" sampled peak scanner RSS {max(peaks[jobs])} KiB")
        print(f"Four-worker speedup: {medians[1] / medians[4]:.2f}x", flush=True)


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts", nargs="*", type=positive, default=[100],
                        help="numbers of repositories to create (default: 100)")
    parser.add_argument("--runs", type=positive, default=3,
                        help="scans per worker count (default: 3)")
    args = parser.parse_args()
    for count in args.counts:
        benchmark(count, args.runs)
