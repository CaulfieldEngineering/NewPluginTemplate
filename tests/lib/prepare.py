"""[Claude 2026-12-29] Marks a new run the moment it is asked for, before the builds, so the dashboard shows every test
as not started instead of the last run's results (Joe, 2026-11-02). Run-All then appends to the same progress.jsonl.

  python tests/lib/prepare.py tests/results/<run>
"""
import platform
import sys
from pathlib import Path

from common import PLATFORM
from run import git_state, progress

if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    progress(folder, 'run-prepare', run='all', machine=platform.node(), platform=PLATFORM, commit=git_state()[0])
