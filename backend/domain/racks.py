from core.errors import DomainError
from domain import assets, order_store
from domain.contracts import ReturnIn


def return_bottle(conn,row,body: ReturnIn,actor):
    if row["status"] not in {"checked","keeper"} or row["starter"]==actor:
        raise DomainError(409,"A separate rack registrar must review a checked or keeper-bound bottle")
    bottle=assets.bottle(conn,row["bottle_code"],lock=True)
    rack=assets.rack(conn,body.rack_code)
    hold=row["status"]=="keeper"
    if hold and not rack["keeper_only"]:
        raise DomainError(409,"A scratch reaching the next shade must return to a keeper rack")
    if not hold and (rack["keeper_only"] or rack["code"]!=bottle["home_rack"]):
        raise DomainError(409,"A checked bottle must return to its original display rack")
    conn.execute("INSERT INTO rack_returns(order_id,rack_code,disposition,registrar,note) VALUES (%s,%s,%s,%s,%s)",
                 (row["id"],body.rack_code,"keeper" if hold else "home",actor,body.note))
    conn.execute("UPDATE sand_bottles SET current_rack=%s WHERE code=%s",(body.rack_code,bottle["code"]))
    conn.execute("UPDATE scratch_orders SET status='racked' WHERE id=%s",(row["id"],))
    return order_store.detail(conn,row["id"])
