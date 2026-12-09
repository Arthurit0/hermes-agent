"""The run-wide backstop for a Hermes home seeded inside the repo checkout.

``tests/conftest.py``'s ``_checkout_home_guard`` sees only the in-process ``initialize_home``; a
subprocess peer, ``finish_profile_layout`` or any other seeding path still leaves an untracked
``SOUL.md`` in the checkout. Test processes run concurrently in one checkout, so only the runner
parent can tell which ``SOUL.md`` appeared during the run: it snapshots before the first file and
checks once after the last. A runner started by a test (the runner's own probe tests) leaves the
check to the outer one, which owns the checkout for the whole run.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

_OWNER_ENV = "HERMES_TEST_CHECKOUT_HOMES_OWNER"


def _untracked_souls(repo_root: Path) -> set[str]:
    """``SOUL.md`` files git does not track, ignored ones included (``tmp/``, ``.hermes/`` and
    ``profiles/`` are ignored and are exactly where a stray home lands). ``-z`` keeps a path with
    spaces whole and unquoted."""
    try:
        out = subprocess.run(["git", "-C", str(repo_root), "ls-files", "-z", "--others", "--",
                              "SOUL.md", "*/SOUL.md"], capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return set()
    return {path for path in out.stdout.split("\0") if path} if out.returncode == 0 else set()


def checkout_souls(repo_root: Path) -> set[str] | None:
    """The snapshot taken before the run, or None when an outer runner already owns the check."""
    if os.environ.get(_OWNER_ENV):
        return None
    os.environ[_OWNER_ENV] = "1"  # inherited by every test process this run starts
    return _untracked_souls(repo_root)


def remove_seeded_homes(repo_root: Path, before: set[str] | None) -> list[str]:
    """The ``SOUL.md`` files that appeared during the run: each is removed (so a rerun seeds it again
    and fails the same way) and reported. Empty when the run seeded none or does not own the check."""
    if before is None:
        return []
    seeded = sorted(_untracked_souls(repo_root) - before)
    for rel in seeded:
        (repo_root / rel).unlink(missing_ok=True)
    if seeded:
        print(f"\n=== ✗ tests seeded Hermes homes inside the repo checkout: {seeded} (removed). A relative "
              "home or cwd: use usefixtures('authority_cwd_in_tmp') or run the child with cwd=tmp_path ===",
              file=sys.stderr, flush=True)
    return seeded
