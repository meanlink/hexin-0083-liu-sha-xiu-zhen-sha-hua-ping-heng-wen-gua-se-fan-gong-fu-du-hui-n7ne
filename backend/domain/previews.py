from core.errors import DomainError
from domain import assets, order_store
from domain.contracts import CheckIn
from domain.planning import EDGE_CLEARANCE


def observe(conn,row,body: CheckIn,actor):
    if row["status"]!="preview":
        raise DomainError(409,"Only an in-layer virtual plan may receive a stripe preview")
    layer=assets.layer(conn,row["bottle_code"],row["layer_no"])
    crossed=body.lower_shade_visible or body.observed_mm>layer["thickness_mm"]-EDGE_CLEARANCE
    conn.execute("INSERT INTO stripe_proofs(order_id,observed_mm,lower_shade_visible,observer) VALUES (%s,%s,%s,%s)",
                 (row["id"],body.observed_mm,body.lower_shade_visible,actor))
    conn.execute("UPDATE scratch_orders SET status=%s,keeper_reason=%s WHERE id=%s",
                 ("keeper" if crossed else "checked","lower_layer_visible_in_preview" if crossed else None,row["id"]))
    return order_store.detail(conn,row["id"])
