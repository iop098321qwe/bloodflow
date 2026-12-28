"""Measure sequential and concurrent scans of identical local Git repositories."""

import json
from pathlib import Path
import statistics
import subprocess
import sys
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


def benchmark(count):
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(count):
            init(Path(tmp) / f"repo-{i:04}")
        reference = None
        for jobs in (1, 4):
            times, peaks = [], []
            for _ in range(3):
                rows, elapsed, peak = measure(tmp, jobs)
                if len(rows) != count or (reference is not None and rows != reference):
                    raise SystemExit("missing or inconsistent repositories")
                reference = rows
                times.append(elapsed)
                peaks.append(peak)
            print(f"{count} repos, jobs={jobs}: median {statistics.median(times):.3f}s,"
                  f" sampled peak scanner RSS {max(peaks)} KiB")


if __name__ == "__main__":
    benchmark(int(sys.argv[1]) if len(sys.argv) > 1 else 100)
