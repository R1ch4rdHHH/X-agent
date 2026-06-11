# AI Generated Start
"""Stream subprocess stdout/stderr to logs and parse training progress."""

from __future__ import annotations

import json
import re
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_PROGRESS_RE = re.compile(
    r"XAGENT_PROGRESS\s+pct=(\d+)(?:\s+msg=(.*))?\s*$",
    re.I,
)
_TQDM_PCT_RE = re.compile(r"(\d+)%\|")


def _utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_progress_line(line: str) -> dict[str, Any] | None:
    m = _PROGRESS_RE.search(line)
    if m:
        return {"pct": int(m.group(1)), "message": (m.group(2) or "").strip()}
    tm = _TQDM_PCT_RE.search(line)
    if tm:
        return {"pct": int(tm.group(1)), "message": line.strip()[:200]}
    return None


def write_progress_file(progress_path: Path, pct: int, message: str = "") -> None:
    progress_path.write_text(
        json.dumps(
            {"pct": max(0, min(100, pct)), "message": message, "updated_at": _utc_iso()},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def run_streaming(
    cmd: list[str],
    *,
    cwd: str,
    env: dict[str, str],
    logs_path: Path,
    progress_path: Path,
    timeout: int,
    log_header: str = "",
) -> subprocess.CompletedProcess:
    logs_path.parent.mkdir(parents=True, exist_ok=True)
    head = f"[{_utc_iso()}] 启动训练子进程\n$ {' '.join(cmd)}\n\n"
    if log_header:
        head += log_header
        if not log_header.endswith("\n"):
            head += "\n"
    logs_path.write_text(head, encoding="utf-8")
    write_progress_file(progress_path, 0, "启动中…")

    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        env=env,
    )
    stdout_chunks: list[str] = []
    lock = threading.Lock()

    def _append_log(chunk: str) -> None:
        with lock:
            with logs_path.open("a", encoding="utf-8") as f:
                f.write(chunk)
                f.flush()

    _append_log(f"[{_utc_iso()}] 子进程已启动 pid={proc.pid}，等待训练输出…\n")

    def _reader(pipe, store: list[str]) -> None:
        if pipe is None:
            return
        for line in pipe:
            store.append(line)
            _append_log(line)
            parsed = parse_progress_line(line)
            if parsed:
                write_progress_file(
                    progress_path,
                    parsed["pct"],
                    parsed.get("message") or "",
                )
        pipe.close()

    t_out = threading.Thread(target=_reader, args=(proc.stdout, stdout_chunks), daemon=False)
    t_out.start()
    try:
        returncode = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        _append_log(f"\n[{_utc_iso()}] 超时 ({timeout}s)，已终止子进程\n")
        write_progress_file(progress_path, 100, "超时")
        return subprocess.CompletedProcess(cmd, 124, "".join(stdout_chunks), "")
    t_out.join(timeout=30)
    if returncode == 0:
        write_progress_file(progress_path, 100, "完成")
    else:
        write_progress_file(progress_path, 100, "失败")
    _append_log(f"\n[{_utc_iso()}] 退出码 {returncode}\n")
    return subprocess.CompletedProcess(cmd, returncode, "".join(stdout_chunks), "")


def read_run_progress(artifact_root: Path) -> dict[str, Any] | None:
    path = artifact_root / "progress.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
# AI Generated End
