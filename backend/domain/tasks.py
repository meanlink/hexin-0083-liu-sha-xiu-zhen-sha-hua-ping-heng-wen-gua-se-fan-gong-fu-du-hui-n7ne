from core.errors import DomainError
from domain.planning import plan


def run(conn,kind,payload):
    if kind=="estimate_sand_reveal":
        return plan(conn,payload["order_id"])
    raise DomainError(400,"Unknown worker calculation")
