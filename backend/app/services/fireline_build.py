"""隔离带开设领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。

「下达开设」即开工核对：隔离带开设依据装备库的缺件单等待保障，
关联作业单还有「缺件等待」的缺件单时，工段拿不到工段领用凭条，不能开工；
缺件单一旦匹配到装备并开出凭条（待签收），即视为工段已拿到领取资格，可办理开工核对。
"""
from __future__ import annotations

from app.services.base import BaseModuleService
from app.services.equipment_backorder import EquipmentBackorderService
from app.store import store


class FirelineBuildService(BaseModuleService):
    MODULE = "fireline_build"
    ENTITY = "开设记录"
    OPERATION_TERM = "下达开设"
    ACTION_HOLD = None
    LIST_FIELDS = ["关联火情", "开设位置", "隔离带宽度", "开设长度", "作业队伍", "完成时间", "现场指挥", "备注说明"]
    REQUIRED_FIELDS = ["关联火情", "开设位置", "隔离带宽度"]
    STATUS_ORDER = ["待开设", "开设中", "已开设", "需加宽"]
    ACTION_RULES = {"下达开设": "开设中", "施工登记": "已开设", "完成开设": "需加宽", "加宽作业": "待开设"}
    NEGATIVE_ACTIONS = []

    def _run_action(self, entry_id: int, action: str) -> tuple[dict | None, str]:
        if action == "下达开设":
            waiting = EquipmentBackorderService().waiting_for_fireline(str(entry_id))
            if waiting:
                detail = "；".join(
                    f"缺件单{row['id']}（{row['工段']} 等 {row['工具种类']} ×{row['请求数量']}，"
                    f"当前{row['status']}）"
                    for row in waiting
                )
                return None, (
                    f"作业单 {entry_id} 的装备缺件尚未解除，工段未拿到工段领用凭条，"
                    f"不能办理开工核对：{detail}"
                )
        return super()._run_action(entry_id, action)
