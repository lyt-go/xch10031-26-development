"""缺件领用领域服务：装备库无可用工具时登记缺件单，设备归还后按原作业单办理工段领用凭条。

业务规则：
- 没有可领工具时，工段长登记「缺件单」，必须留下工段、工具种类和请求数量。
- 缺件未解除（缺件等待）时，隔离带工段不能视为已保障，开工核对会被隔离带服务拦下。
- 设备归还后从原作业单办理：匹配同工具种类且待机的装备，生成唯一的工段领用凭条，
  同一台归还设备只能产生一条有效的领取资格（待签收/已领用）。
- 签收前断开会留下「待签收」占用，可查明仍在等待；重新打开原单可继续签收或取消。
- 已确认的领用退回仓库后凭条仍可查回，状态转为已归还，原凭条编号保留。
"""
from __future__ import annotations

from typing import Any

from app.services.base import BaseModuleService
from app.store import store


class EquipmentBackorderService(BaseModuleService):
    MODULE = "equipment_backorder"
    ENTITY = "缺件单"
    OPERATION_TERM = "缺件登记"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "缺件单号", "关联作业单", "工段", "工具种类", "请求数量",
        "装备编号", "凭条编号", "登记时间", "备注说明",
    ]
    REQUIRED_FIELDS = ["关联作业单", "工段", "工具种类", "请求数量"]
    STATUS_ORDER = ["缺件等待", "待签收", "已领用", "已归还", "已取消"]
    ACTION_RULES = {
        "匹配归还装备": "待签收",
        "签收领用": "已领用",
        "退回仓库": "已归还",
        "取消缺件": "已取消",
    }
    NEGATIVE_ACTIONS = ["取消缺件"]

    # 占用设备的有效领取资格状态：同一设备在此状态下不允许再次匹配。
    ACTIVE_QUALIFICATION_STATUS = ("待签收", "已领用")

    def run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        with store.edit(self.MODULE):
            entry, message = self._run_action(entry_id, action)
        if entry is not None:
            # 缺件事务提交后再同步装备状态，避免跨模块嵌套事务；装备归还会继续通知候补单。
            self._sync_equipment(entry, action)
        return entry, message

    def _create_entry(self, values: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
        missing = [
            field for field in self.REQUIRED_FIELDS
            if not str(values.get(field) or "").strip()
        ]
        if missing:
            return None, missing
        quantity_raw = str(values.get("请求数量") or "").strip()
        try:
            quantity = int(quantity_raw)
        except (TypeError, ValueError):
            return None, ["请求数量（须为正整数）"]
        if quantity <= 0:
            return None, ["请求数量（须为正整数）"]
        rows = store.rows(self.MODULE)
        entry = {"id": max((int(row.get("id", 0)) for row in rows), default=0) + 1}
        entry.update({field: values.get(field) for field in self.LIST_FIELDS})
        entry["请求数量"] = quantity
        entry["装备编号"] = ""
        entry["凭条编号"] = ""
        entry["status"] = self.STATUS_ORDER[0]
        entry["pending"] = True
        entry["abnormal"] = False
        rows.append(entry)
        return entry, []

    def _run_action(self, entry_id: int, action: str) -> tuple[dict[str, Any] | None, str]:
        entry = store.find(self.MODULE, entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        target = self.ACTION_RULES.get(action)
        if target is None:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"

        status = entry.get("status")
        if action == "匹配归还装备":
            if status != "缺件等待":
                return None, f"缺件单 {entry_id} 当前为「{status}」，只有缺件等待中的单据才能办理匹配"
            device = self._find_available_device(str(entry["工具种类"]))
            if device is None:
                return None, (
                    f"装备库暂无待机的「{entry['工具种类']}」，"
                    f"缺件单 {entry_id} 继续等待，工段尚未保障"
                )
            entry["装备编号"] = str(device["装备名称"])
            entry["凭条编号"] = self._next_voucher_no(store.rows(self.MODULE))
            entry["status"] = target
            entry["pending"] = True
            entry["abnormal"] = False
            return entry, (
                f"已为缺件单 {entry_id} 匹配归还装备「{entry['装备编号']}」，"
                f"生成工段领用凭条 {entry['凭条编号']}，等待工段长签收"
            )

        if action == "签收领用":
            if status != "待签收":
                return None, f"缺件单 {entry_id} 当前为「{status}」，只有待签收的凭条才能签收领用"
            if not entry.get("凭条编号") or not entry.get("装备编号"):
                return None, "缺少工段领用凭条或装备编号，无法签收"
            entry["status"] = target
            entry["pending"] = True
            entry["abnormal"] = False
            return entry, (
                f"工段已凭凭条 {entry['凭条编号']} 签收「{entry['装备编号']}」，"
                f"缺件单 {entry_id} 完成领用"
            )

        if action == "退回仓库":
            if status != "已领用":
                return None, f"缺件单 {entry_id} 当前为「{status}」，只有已领用的凭条才能退回仓库"
            entry["status"] = target
            # 已确认的领用退回后仍能凭原凭条编号查回，凭条编号与装备编号保留。
            entry["pending"] = False
            entry["abnormal"] = False
            return entry, (
                f"装备「{entry['装备编号']}」已退回仓库，凭条 {entry['凭条编号']} 留存可查"
            )

        # 取消缺件：待签收（签收前断开）或仍在缺件等待都允许撤销，释放占用。
        if status not in ("缺件等待", "待签收"):
            return None, f"缺件单 {entry_id} 当前为「{status}」，不能取消"
        entry["status"] = target
        entry["pending"] = False
        entry["abnormal"] = True
        return entry, f"缺件单 {entry_id} 已取消，占用已释放"

    def _find_available_device(self, tool_type: str) -> dict[str, Any] | None:
        """挑一台同工具种类、当前待机且没有被有效领取资格占用的装备。"""
        occupied = {
            str(row.get("装备编号"))
            for row in store.rows(self.MODULE)
            if row.get("status") in self.ACTIVE_QUALIFICATION_STATUS and row.get("装备编号")
        }
        for device in store.rows("equipment_use"):
            if str(device.get("装备类型")) != tool_type:
                continue
            if str(device.get("status")) != "待机":
                continue
            if str(device.get("装备名称")) in occupied:
                continue
            return device
        return None

    @staticmethod
    def _next_voucher_no(rows: list[dict[str, Any]]) -> str:
        sequence = 1
        for row in rows:
            code = str(row.get("凭条编号") or "")
            if code.startswith("LJT-"):
                try:
                    sequence = max(sequence, int(code.removeprefix("LJT-")) + 1)
                except ValueError:
                    continue
        return f"LJT-{sequence:04d}"

    def waiting_for_fireline(self, fireline_id: str) -> list[dict[str, Any]]:
        """返回指定隔离带作业单仍在缺件等待的单据（凭条开出即视为已拿到领取资格）。"""
        target = str(fireline_id)
        return [
            row for row in store.rows(self.MODULE)
            if target in str(row.get("关联作业单", ""))
            and row.get("status") == "缺件等待"
        ]

    def _sync_equipment(self, ticket: dict[str, Any], action: str) -> None:
        """凭条签收后装备转使用中；退回仓库后装备回待机，并触发候补缺件单续办。"""
        from app.services.equipment_use import EquipmentUseService

        name = str(ticket.get("装备编号") or "")
        if not name:
            return
        equipment = next(
            (row for row in store.rows("equipment_use") if str(row.get("装备名称")) == name),
            None,
        )
        if equipment is None:
            return
        service = EquipmentUseService()
        if action == "签收领用" and equipment.get("status") == "待机":
            service.run_action(int(equipment["id"]), "领用登记")
        elif action == "退回仓库" and equipment.get("status") == "使用中":
            service.run_action(int(equipment["id"]), "归还登记")
