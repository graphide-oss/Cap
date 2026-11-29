#!/usr/bin/env python3
"""bench.py OUT NOTES_ROUNDS EDITOR_ROUNDS: arms pre4506 / head / fix x conditions noax / ax, interleaved per round.
Notes: CAP_GPUI_DOCS_BENCH draw,page_scroll,switch (as the 0.6.4 gate). Editor: CAP_GPUI_AUTO_TIMELINE_BENCH (as gpui-app-bench.py).
ax = .cx/axpoll polls the app every 250 ms from launch. Each run counts "Accessibility activated" lines."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

OUT = Path(sys.argv[1]); NOTES = int(sys.argv[2]); EDITOR = int(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
ROOT = Path(os.environ["CX_ROOT"])
ARMS = ["pre4506", "head", "fix"]
BIN = {a: ROOT / "apps" / a / "bin/cap-gpui" for a in ARMS}
AXPOLL = ROOT / "axpoll"
FIXTURE = ROOT / "performance-fixtures/reference-recording.cap"
LINE = re.compile(r"(documents-bench|timeline-bench): (\S+) ([\d.]+) mean / ([\d.]+) p50 / ([\d.]+) p95")
STORE = {"general_settings": {"hasCompletedOnboarding": True, "hasCompletedStartup": True, "enableNotifications": False,
                              "enableTelemetry": False, "recordingCountdown": 0},
         "recording_start_safety": {"confirmBeforeRecordingWithoutMicrophone": False}}


def run(kind, arm, cond, rnd):
    with tempfile.TemporaryDirectory(prefix="cx-") as d:
        d = Path(d)
        for sub in ("recordings", "logs"):
            (d / sub).mkdir(parents=True)
        (d / "store").write_text(json.dumps(STORE))
        env = dict(os.environ, CAP_GPUI_APP_DATA_DIR=str(d), CAP_GPUI_RECORDINGS_DIR=str(d / "recordings"),
                   CAP_GPUI_LOG_DIR=str(d / "logs"), CAP_GPUI_NO_TRAY="1", CAP_GPUI_NO_MENUS="1",
                   RUST_LOG="warn,gpui::window=info")
        if kind == "notes":
            env.update(CAP_GPUI_DOCS_SEED="12", CAP_GPUI_DOCS_LONG="8", CAP_GPUI_DOCS_OPEN="home",
                       CAP_GPUI_DOCS_STATE="note:0,wait:3000", CAP_GPUI_DOCS_BENCH="draw,page_scroll,switch",
                       CAP_GPUI_DOCS_QUIT="1")
            timeout = 300
        else:
            project = d / FIXTURE.name
            shutil.copytree(FIXTURE, project)
            env.update(CAP_GPUI_AUTO_NO_MIC="1", CAP_GPUI_AUTO_EDITOR=str(project), CAP_GPUI_AUTO_TIMELINE_BENCH="1",
                       CAP_GPUI_MUTE_AUDIO="1")
            timeout = 900
        log = OUT / "logs" / f"{kind}-{rnd}-{arm}-{cond}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        t0 = time.monotonic()
        with open(log, "w") as out:
            p = subprocess.Popen([str(BIN[arm])], env=env, stdout=out, stderr=subprocess.STDOUT)
            poll = None
            if cond == "ax":
                poll = subprocess.Popen([str(AXPOLL), str(p.pid), "250"], stdout=out, stderr=subprocess.STDOUT)
            try:
                rc = p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                p.kill()
                rc = "timeout"
            if poll:
                try:
                    poll.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    poll.kill()
        text = log.read_text(errors="replace")
        for f in (d / "logs").rglob("*"):
            if f.is_file():
                text += f.read_text(errors="replace")
    metrics = {m[2]: {"mean": float(m[3]), "p50": float(m[4]), "p95": float(m[5])} for m in LINE.finditer(text)}
    row = {"kind": kind, "arm": arm, "cond": cond, "round": rnd, "rc": rc, "secs": round(time.monotonic() - t0, 1),
           "activations": text.count("Accessibility activated"), "metrics": metrics,
           "axpoll": re.findall(r"axpoll .*", text)}
    with (OUT / "rows.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    print(kind, rnd, arm, cond, "rc", rc, "secs", row["secs"], "activations", row["activations"],
          "metrics", len(metrics), row["axpoll"], flush=True)


def order(rnd):
    arms = ARMS[rnd % 3:] + ARMS[:rnd % 3]
    conds = ["noax", "ax"] if rnd % 2 == 0 else ["ax", "noax"]
    return [(a, c) for c in conds for a in arms]


kinds = os.environ.get("CX_KINDS", "notes,editor").split(",")
if "notes" in kinds:
    for rnd in range(NOTES):
        for arm, cond in order(rnd):
            run("notes", arm, cond, rnd)
if "editor" in kinds:
    for rnd in range(EDITOR):
        for arm, cond in order(rnd):
            run("editor", arm, cond, rnd)
print("CX_BENCH_DONE", flush=True)
