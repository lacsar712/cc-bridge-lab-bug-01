"""锁定高度符号写反：切流看板（修复后，指纹由只读归档真值派生）。"""
from __future__ import annotations

from app.services import hgtflip as core


def board():
    d = core.dashboard()
    d["cutover_fp"] = core.cutover_fp()
    d["reject_refresh"] = True
    return d


def append_cutover(ref_id: int, note: str = "") -> dict:
    d = core.reconcile_lane(note or f"cutover-{ref_id}")
    d["ref_id"] = ref_id
    return d


def stale_refresh_guard() -> dict:
    """拒回刷：旧轨快照不得回灌。"""
    return {"reject_refresh": True, "stale": False, "chip": core.panel_chip()}
