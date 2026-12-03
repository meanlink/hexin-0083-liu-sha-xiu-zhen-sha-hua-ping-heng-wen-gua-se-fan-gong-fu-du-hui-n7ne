from core.errors import DomainError
from domain import assets, calibration, order_store
from domain.contracts import CheckIn, WithdrawIn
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


def withdraw(conn,row,body: WithdrawIn | None,actor):
    """撤回错录预览：原实测行保留并打撤回标记，同类分类登记重算。"""
    proof=conn.execute("SELECT * FROM stripe_proofs WHERE order_id=%s FOR UPDATE",(row["id"],)).fetchone()
    if proof is None:
        raise DomainError(404,"No stripe preview is recorded for this order")
    if proof["withdrawn_at"] is None:
        reason=(body.reason if body is not None and body.reason else None) or "Misrecorded preview withdrawn"
        conn.execute(
            "UPDATE stripe_proofs SET withdrawn_at=now(), withdrawn_by=%s, withdraw_reason=%s WHERE order_id=%s",
            (actor,reason,row["id"]),
        )
        bottle=assets.bottle(conn,row["bottle_code"])
        calibration.request_recalculation(conn,bottle["packing"])
    return order_store.detail(conn,row["id"])
