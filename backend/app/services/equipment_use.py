"""装备使用领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。

装备归还入库后会通知缺件领用模块，让等待同工具种类的缺件单可以从原作业单续办。
"""
from __future__ import annotations

from app.services.base import BaseModuleService
from app.services.equipment_backorder import EquipmentBackorderService
from app.store import store


class EquipmentUseService(BaseModuleService):
    MODULE = "equipment_use"
    ENTITY = "装备档案"
    OPERATION_TERM = "领用登记"
    ACTION_HOLD = None
    LIST_FIELDS = ["装备名称", "装备类型", "存放地点", "使用状态", "保养日期", "责任人", "登记日期", "备注说明"]
    REQUIRED_FIELDS = ["装备名称", "装备类型", "存放地点"]
    STATUS_ORDER = ["待机", "使用中", "保养中", "维修中", "已报废"]
    # 领用：待机 → 使用中；归还：使用中 → 待机（原配置两条流转接反，按业务纠正）。
    ACTION_RULES = {"领用登记": "使用中", "归还登记": "待机", "保养记录": "保养中", "报废处置": "维修中"}
    NEGATIVE_ACTIONS = []

    def run_action(self, entry_id: int, action: str) -> tuple[dict | None, str]:
        with store.edit(self.MODULE):
            entry, message = self._run_action(entry_id, action)
            returned = (
                action == "归还登记"
                and entry is not None
                and entry.get("status") == "待机"
            )
        if returned:
            # 归还事务已提交，再让缺件模块尝试匹配；匹配失败不改变装备已入库的事实。
            self._notify_backorder(entry)
        return entry, message

    def _run_action(self, entry_id: int, action: str):
        entry = store.find(self.MODULE, entry_id)
        if entry is not None:
            if action == "领用登记" and entry.get("status") != "待机":
                return None, (
                    f"装备「{entry.get('装备名称')}」当前为「{entry.get('status')}」，"
                    "只有待机装备才能领用登记"
                )
            if action == "归还登记" and entry.get("status") != "使用中":
                return None, (
                    f"装备「{entry.get('装备名称')}」当前为「{entry.get('status')}」，"
                    "只有使用中的装备才能归还登记"
                )
        entry, message = super()._run_action(entry_id, action)
        if entry is not None:
            # 列表里的「使用状态」与状态机保持一致，避免两个字段互相矛盾。
            entry["使用状态"] = entry["status"]
        return entry, message

    @staticmethod
    def _notify_backorder(equipment: dict) -> None:
        service = EquipmentBackorderService()
        tool_type = str(equipment.get("装备类型", ""))
        candidates = [
            row for row in store.rows(service.MODULE)
            if row.get("status") == "缺件等待" and str(row.get("工具种类")) == tool_type
        ]
        for ticket in candidates:
            matched, _ = service.run_action(int(ticket["id"]), "匹配归还装备")
            if matched is not None:
                # 同一台归还设备只能形成一条有效领取资格，匹配成功一台即停止。
                return
