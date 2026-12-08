"""Safe subprocess wrapper around official DingTalk Workspace CLI (`dws`)."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DWS_CONFIG_DIR = r"D:\Tools\dws\config"


class DwsError(RuntimeError):
    def __init__(self, message: str, *, code: str = "", permanent: bool = False, raw: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.permanent = permanent
        self.raw = raw


def is_auth_expired_error(message: str) -> bool:
    low = (message or "").lower()
    return any(
        tok in low
        for tok in (
            "dws auth login",
            "resolve access token",
            "token exchange failed",
            "authcode.notfound",
            "登录态",
            "重新授权",
            "unauthorized",
        )
    )


def classify_dws_error(payload: Any) -> tuple[str, str, bool]:
    """Return (message, error_code, is_permanent_restriction)."""
    if isinstance(payload, dict):
        err = payload.get("error") if isinstance(payload.get("error"), dict) else payload
        msg = str(err.get("message") or payload.get("message") or "Unknown DWS error")
        code = str(err.get("server_error_code") or err.get("upstream_code") or err.get("reason") or "")
        low = (msg + " " + code).lower()
        permanent = any(
            token in low
            for token in (
                "forbidden.accessdenied",
                "防泄漏",
                "dlp",
                "no permission",
                "permission denied",
                "notfound",
                "not_found",
            )
        )
        return msg, code, permanent
    txt = str(payload or "Unknown DWS error")[:300]
    return txt, "", False


def run_dws_json(
    args: list[str],
    *,
    dws_config_dir: str = DEFAULT_DWS_CONFIG_DIR,
    cwd: Path | None = None,
    timeout: int = 300,
) -> dict[str, Any]:
    dws_bin = shutil.which("dws")
    if not dws_bin:
        raise DwsError("`dws` CLI not found in PATH.", code="missing_cli", permanent=False)
    env = os.environ.copy()
    if dws_config_dir:
        env["DWS_CONFIG_DIR"] = dws_config_dir
    proc = subprocess.run(
        [dws_bin, *args],
        cwd=str((cwd or PROJECT_ROOT).resolve()),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )
    raw = (proc.stdout or "").strip()
    if not raw and proc.stderr:
        raw = proc.stderr.strip()
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            return data
        return {"ok": proc.returncode == 0, "data": data}
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start >= 0 and end > start:
            try:
                data = json.loads(raw[start : end + 1])
                if isinstance(data, dict):
                    return data
            except json.JSONDecodeError:
                pass
        return {
            "ok": False,
            "__parseError": True,
            "exitCode": proc.returncode,
            "raw": raw[:1200],
            "stderr": (proc.stderr or "")[:600],
        }
