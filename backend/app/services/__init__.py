"""领域服务注册表：通用资源路由按模块 key 分派到独立业务服务。"""
from __future__ import annotations

from app.services.base import BaseModuleService
from app.services.watchtower_reg import WatchtowerRegService
from app.services.fire_risk import FireRiskService
from app.services.patrol_team import PatrolTeamService
from app.services.duty_watch import DutyWatchService
from app.services.fire_report import FireReportService
from app.services.dispatch_order import DispatchOrderService
from app.services.fireline_build import FirelineBuildService
from app.services.equipment_use import EquipmentUseService
from app.services.equipment_backorder import EquipmentBackorderService
from app.services.aerial_patrol import AerialPatrolService
from app.services.fireban_issue import FirebanIssueService
from app.services.training_exercise import TrainingExerciseService
from app.services.weather_station import WeatherStationService
from app.services.burn_area import BurnAreaService
from app.services.rehab_plan import RehabPlanService
from app.services.propaganda_camp import PropagandaCampService
from app.services.violate_record import ViolateRecordService
from app.services.volunteer_team import VolunteerTeamService
from app.services.fund_expend import FundExpendService

SERVICES: dict[str, BaseModuleService] = {
    "watchtower_reg": WatchtowerRegService(),
    "fire_risk": FireRiskService(),
    "patrol_team": PatrolTeamService(),
    "duty_watch": DutyWatchService(),
    "fire_report": FireReportService(),
    "dispatch_order": DispatchOrderService(),
    "fireline_build": FirelineBuildService(),
    "equipment_use": EquipmentUseService(),
    "equipment_backorder": EquipmentBackorderService(),
    "aerial_patrol": AerialPatrolService(),
    "fireban_issue": FirebanIssueService(),
    "training_exercise": TrainingExerciseService(),
    "weather_station": WeatherStationService(),
    "burn_area": BurnAreaService(),
    "rehab_plan": RehabPlanService(),
    "propaganda_camp": PropagandaCampService(),
    "violate_record": ViolateRecordService(),
    "volunteer_team": VolunteerTeamService(),
    "fund_expend": FundExpendService(),
}


def service_for(module: str) -> BaseModuleService | None:
    return SERVICES.get(module)
