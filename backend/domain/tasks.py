from core.errors import DomainError
from domain import calibration


def run(conn,kind,payload):
    if kind=="estimate_sand_reveal":
        from domain.planning import plan
        return plan(conn,payload["order_id"])
    if kind=="recalibrate_packing":
        return calibration.recalculate(conn,payload["packing"])
    raise DomainError(400,"Unknown worker calculation")
