"""锁定高度符号写反审计汇总。"""
from __future__ import annotations

from app.services import hgtflip as core
from app.services import hgtflip_cutover as cut
from app.services import hgtflip_dualwrite as dual


def audit_summary():
    return {
        "core": core.dashboard(),
        "cutover": cut.board(),
        "dual": dual.dual_board(),
        "half": core.half_fix_display(),
    }
