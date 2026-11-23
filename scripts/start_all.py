#!/usr/bin/env python3
"""
Single-command launcher for the entire AutoPulse stack:
  - AutoPulse Copilot & War-Room UI -> 0.0.0.0:8101 (Live Browser Preview)
  - System 1 (`plant-mes`)          -> 127.0.0.1:8201
  - System 2 (`warranty-qms`)       -> 127.0.0.1:8202
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    env = {**os.environ}
    npm_global = str(Path.home() / ".npm-global" / "bin")
    if npm_global not in env.get("PATH", ""):
        env["PATH"] = f"{npm_global}:{env.get('PATH', '')}"

    env.setdefault("PLANT_MES_URL", "http://127.0.0.1:8201")
    env.setdefault("WARRANTY_QMS_URL", "http://127.0.0.1:8202")
    port = env.get("PORT", "8101")

    venv_py = ROOT / ".venv" / "bin" / "python"
    py_exe = str(venv_py) if venv_py.exists() else sys.executable

    procs: list[subprocess.Popen[bytes]] = []

    def shutdown(*_: object) -> None:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            try:
                p.wait(timeout=4)
            except subprocess.TimeoutExpired:
                p.kill()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    print(f"▶ Starting AutoPulse Cross-System Copilot & War-Room UI on http://0.0.0.0:{port} ...")
    procs.append(
        subprocess.Popen(
            [py_exe, "-m", "uvicorn", "copilot.server:app", "--host", "0.0.0.0", "--port", port],
            cwd=str(ROOT),
            env=env,
        )
    )

    print("▶ Starting Legacy System 1: plant-mes on http://127.0.0.1:8201 ...")
    procs.append(
        subprocess.Popen(
            [py_exe, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8201"],
            cwd=str(ROOT / "systems" / "plant-mes"),
            env=env,
        )
    )

    print("▶ Starting Legacy System 2: warranty-qms on http://127.0.0.1:8202 ...")
    procs.append(
        subprocess.Popen(
            [py_exe, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8202"],
            cwd=str(ROOT / "systems" / "warranty-qms"),
            env=env,
        )
    )

    while True:
        for p in procs:
            if p.poll() is not None:
                shutdown()
        time.sleep(1.0)


if __name__ == "__main__":
    raise SystemExit(main())
