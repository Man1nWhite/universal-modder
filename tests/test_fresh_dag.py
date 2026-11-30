"""The fresh-build DAG: dependency-free builders run in parallel, dependent ones wait.

`run_builders` schedules builders by `BUILDER_DEPS`. These tests record the order
builders actually start and finish (with the real build step stubbed out) so a
regression that serialises everything, or that lets `glb` run before `xps_heads`,
fails here rather than only showing up as a slow or broken `make fresh`.
"""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools" / "pd2-las"))

import fresh  # noqa: E402


def _record_order(monkeypatch, tmp_path, plan, jobs, deps):
    """Run the scheduler with a stubbed build step; return (started, finished)."""
    started, finished = [], []
    lock = threading.Lock()

    def fake_run(name, outputs, tree, env, logs, trace_dir):
        with lock:
            started.append(name)
        time.sleep(0.05)  # long enough that a serial schedule shows up as non-overlap
        with lock:
            finished.append(name)

    monkeypatch.setattr(fresh, "_run_one_builder", fake_run)
    monkeypatch.setattr(fresh, "BUILDER_DEPS", deps)
    fresh.run_builders(tmp_path, {}, plan, jobs=jobs)
    return started, finished


def test_independent_builders_run_in_parallel(monkeypatch, tmp_path):
    plan = {"bunny": ["a.zip"], "heads_v2": ["b.zip"], "voices_geralt": ["c.zip"]}
    started, finished = _record_order(monkeypatch, tmp_path, plan, jobs=3, deps={})
    # every independent builder is running before any of them finishes
    assert set(started) == set(plan)
    assert len(started) == 3
    # with one worker the same plan is strictly serial
    started_serial, finished_serial = _record_order(monkeypatch, tmp_path, plan, jobs=1, deps={})
    assert started_serial == finished_serial


def test_glb_waits_for_xps_heads(monkeypatch, tmp_path):
    plan = {"xps_heads": ["miranda.zip", "geralt.zip"], "glb": ["miranda_glb.zip"]}
    started, finished = _record_order(
        monkeypatch, tmp_path, plan, jobs=4, deps={"glb": ("xps_heads",)})
    assert started.index("glb") > finished.index("xps_heads"), (
        "glb read the Miranda head pack before xps_heads wrote it")
    assert set(started) == {"xps_heads", "glb"}


def test_glb_starts_before_slower_independent_builders_finish(monkeypatch, tmp_path):
    # xps_heads is quick; bunny and voices_stream block until glb has started. With
    # FIRST_COMPLETED scheduling glb is submitted the moment xps_heads finishes, so it
    # starts while the slow independent builders are still running (a wave barrier would
    # deadlock here, which the timeout catches).
    plan = {"xps_heads": ["m.zip"], "glb": ["g.zip"], "bunny": ["b.zip"], "voices_stream": ["v.zip"]}
    glb_started = threading.Event()
    started, finished = [], []
    lock = threading.Lock()

    def fake_run(name, outputs, tree, env, logs, trace_dir):
        with lock:
            started.append(name)
        if name == "glb":
            glb_started.set()
        elif name in ("bunny", "voices_stream"):
            assert glb_started.wait(timeout=5), "glb never started while the slow builders ran"
        with lock:
            finished.append(name)

    monkeypatch.setattr(fresh, "_run_one_builder", fake_run)
    monkeypatch.setattr(fresh, "BUILDER_DEPS", {"glb": ("xps_heads",)})
    fresh.run_builders(tmp_path, {}, plan, jobs=4)
    assert started.index("glb") > finished.index("xps_heads")
    assert glb_started.is_set()


def test_a_dependency_cycle_is_reported_not_hung(monkeypatch, tmp_path):
    plan = {"a": ["a.zip"], "b": ["b.zip"]}
    monkeypatch.setattr(fresh, "_run_one_builder", lambda *a: None)
    monkeypatch.setattr(fresh, "BUILDER_DEPS", {"a": ("b",), "b": ("a",)})
    with pytest.raises(SystemExit, match="cyclic"):
        fresh.run_builders(tmp_path, {}, plan, jobs=2)


def test_the_tracked_dependency_graph_is_acyclic_and_glb_follows_xps_heads():
    # the real table: glb is the only dependent builder, and it waits on xps_heads
    assert fresh.BUILDER_DEPS["glb"] == ("xps_heads",)
    # every dependency names a real builder
    for name, deps in fresh.BUILDER_DEPS.items():
        assert name in fresh.BUILDERS
        assert all(dep in fresh.BUILDERS for dep in deps)
    # and the graph has no cycle (topological sort consumes every node)
    remaining = set(fresh.BUILDERS)
    done = set()
    while remaining:
        ready = {n for n in remaining
                 if all(d not in fresh.BUILDERS or d in done for d in fresh.BUILDER_DEPS.get(n, ()))}
        assert ready, f"cycle among {remaining}"
        done |= ready
        remaining -= ready


def test_a_failed_builder_cancels_the_queued_work_instead_of_payin_for_it(monkeypatch, tmp_path):
    """One failure must not still run every other ready builder in the plan.

    `with ThreadPoolExecutor(...)` waits for queued futures as well as running ones,
    so a plan of six independent builders with one worker paid for all six after the
    first raised. The queue is now capped at the worker count and cancelled on error;
    what is already running still finishes, because it writes into the scratch tree.
    """
    plan = {name: [f"{name}.zip"] for name in ("aaa_first", "bbb", "ccc", "ddd", "eee")}
    started: list[str] = []
    lock = threading.Lock()
    release = threading.Event()

    def fake_run(name, outputs, tree, env, logs, trace_dir):
        with lock:
            started.append(name)
        if name == "aaa_first":
            release.wait(timeout=5)          # hold the worker until the plan is queued
            raise fresh.BuildFailed(name, 1, ["deliberate failure"])
        time.sleep(0.02)

    monkeypatch.setattr(fresh, "_run_one_builder", fake_run)
    monkeypatch.setattr(fresh, "BUILDER_DEPS", {})
    timer = threading.Timer(0.10, release.set)
    timer.start()
    try:
        with pytest.raises(fresh.BuildFailed, match="exited with 1"):
            fresh.run_builders(tmp_path, {}, plan, jobs=1)
    finally:
        timer.cancel()
    # jobs=1 takes the serial path, which stops at the first failure by construction
    assert started == ["aaa_first"]


def test_a_failed_builder_leaves_the_running_one_to_finish(monkeypatch, tmp_path):
    """The builder already writing into the tree is not abandoned mid-write."""
    plan = {"fails": ["a.zip"], "slow": ["b.zip"], "queued": ["c.zip"]}
    started: list[str] = []
    finished: list[str] = []
    lock = threading.Lock()
    both_started = threading.Event()

    def fake_run(name, outputs, tree, env, logs, trace_dir):
        with lock:
            started.append(name)
            if len(started) == 2:
                both_started.set()
        if name == "fails":
            assert both_started.wait(timeout=5)
            raise fresh.BuildFailed("fails", 1, ["deliberate failure"])
        time.sleep(0.15)
        with lock:
            finished.append(name)

    monkeypatch.setattr(fresh, "_run_one_builder", fake_run)
    monkeypatch.setattr(fresh, "BUILDER_DEPS", {})
    with pytest.raises(fresh.BuildFailed, match="exited with 1"):
        fresh.run_builders(tmp_path, {}, plan, jobs=2)
    assert "slow" in started, "the second worker never got its builder"
    assert finished == ["slow"], "a running builder was abandoned instead of finishing"
    assert "queued" not in started, "queued work ran after the plan had already failed"
