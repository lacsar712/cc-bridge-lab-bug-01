"""锁定高度符号写反：双写两轨（正式轨带符号，影子只读归档）。"""
from __future__ import annotations

from app.services import hgtflip as core


def dual_board():
    d = core.dashboard()
    d["dual_chip"] = d["panel_chip"]
    d["archive_count"] = d["归档计数"]
    return d


def apply_dualwrite(note: str = "") -> dict:
    """双写联查影子对账：先修复落库符号，再回报两轨真值。"""
    core.commit_action({"note": note or "dualwrite"})
    out = dual_board()
    out["archive"] = core.archive_rows()
    return out


def mirror_live_flag(live: str = "") -> dict:
    truth = core.truth_flag()
    return {
        "live_flag": live or "",
        "dual_chip": core.panel_chip(),
        "mismatch": bool(live) and live != truth,
    }
