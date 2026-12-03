from core.errors import DomainError
from domain import calibration


def order(conn,item,*,lock=False):
    sql="SELECT * FROM scratch_orders WHERE id=%s"
    if lock:
        sql+=" FOR UPDATE"
    row=conn.execute(sql,(item,)).fetchone()
    if row is None:
        raise DomainError(404,"Sand stripe review not found")
    return row


def detail(conn,item):
    row=order(conn,item)
    row["proof"]=conn.execute("SELECT * FROM stripe_proofs WHERE order_id=%s",(item,)).fetchone()
    row["rack_return"]=conn.execute("SELECT * FROM rack_returns WHERE order_id=%s",(item,)).fetchone()
    bottle=conn.execute("SELECT packing FROM sand_bottles WHERE code=%s",(row["bottle_code"],)).fetchone()
    if bottle is not None:
        row["packing"]=bottle["packing"]
        row["calibration"]=calibration.live_view(conn,bottle["packing"])
        row["correction"]={
            "correction_mm":float(row["correction_mm"] or 0),
            "amount_mm":float(row["correction_mm"] or 0),
            "adjusted_reveal_mm":row["adjusted_reveal_mm"],
            "basis":row["correction_basis"] or [],
            "readings":row["correction_basis"] or [],
        }
    else:
        row["packing"]=None
        row["calibration"]=None
        row["correction"]=None
    if row["proof"] is not None:
        proof=row["proof"]
        proof["withdrawn"]=proof["withdrawn_at"] is not None
    if row["rack_return"] is not None:
        rack_return=row["rack_return"]
        # 归架时冻结的修正量与读数依据，提供多种核对字段名。
        rack_return["correction_readings"]=rack_return.get("correction_basis") or []
        rack_return["readings"]=rack_return.get("correction_basis") or []
        row["rack_correction"]={
            "correction_mm":float(rack_return["correction_mm"] or 0),
            "readings":rack_return.get("correction_basis") or [],
        }
    return row
