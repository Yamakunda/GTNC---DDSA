from .base import Event, PlanResult, Planner
from .rrt_star import RRTStar
from .informed_rrt_star import InformedRRTStar


def make_planner(spec: dict) -> Planner:
    """Tạo planner từ một dict trong file config YAML."""
    spec = dict(spec)
    cls = spec.pop("cls")
    spec.pop("name", None)
    if cls == "rrt_star":
        return RRTStar(**spec)
    if cls == "informed_rrt_star":
        return InformedRRTStar(**spec)
    if cls == "ompl":
        from .ompl_bridge import OMPLPlanner      # import muộn: OMPL là phụ thuộc tùy chọn
        return OMPLPlanner(**spec)
    raise ValueError(f"không biết planner {cls}")


__all__ = ["Event", "PlanResult", "Planner", "RRTStar", "InformedRRTStar", "make_planner"]
