"""The runner parent's backstop for a Hermes home seeded inside the checkout
(``scripts/run_tests_checkout_homes.py``)."""

from __future__ import annotations

import subprocess

from scripts import run_tests_checkout_homes as homes


def _checkout(tmp_path):
    root = tmp_path / "checkout"  # the fixture's own Hermes home sits in tmp_path itself
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / ".gitignore").write_text("tmp/\nprofiles/\n")
    return root


def _seed(root, *rels):
    for rel in rels:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")


def test_a_run_that_seeds_homes_reports_and_removes_only_those(monkeypatch, tmp_path):
    monkeypatch.delenv(homes._OWNER_ENV, raising=False)
    root = _checkout(tmp_path)
    _seed(root, "kept/SOUL.md")  # there before the run: not this run's doing, left alone
    before = homes.checkout_souls(root)
    assert before == {"kept/SOUL.md"}
    seeded = ("tmp/SOUL.md", "profiles/fixture/SOUL.md", "test home/SOUL.md", "SOUL.md")
    _seed(root, *seeded)  # ignored dirs and a path with a space are seen too

    assert homes.remove_seeded_homes(root, before) == sorted(seeded)
    assert not any((root / rel).exists() for rel in seeded)
    assert (root / "kept/SOUL.md").exists()
    assert homes.remove_seeded_homes(root, before) == []


def test_a_runner_started_by_a_test_leaves_the_check_to_the_outer_run(monkeypatch, tmp_path):
    monkeypatch.delenv(homes._OWNER_ENV, raising=False)
    root = _checkout(tmp_path)
    assert homes.checkout_souls(root) == set()  # the outer runner owns it from here
    _seed(root, "zz/SOUL.md")
    nested = homes.checkout_souls(root)
    assert nested is None
    assert homes.remove_seeded_homes(root, nested) == [] and (root / "zz/SOUL.md").exists()
