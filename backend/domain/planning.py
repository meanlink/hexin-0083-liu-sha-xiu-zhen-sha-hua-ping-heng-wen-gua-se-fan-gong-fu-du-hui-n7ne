from psycopg.types.json import Jsonb

from domain import assets, calibration, order_store, robust_width

EDGE_CLEARANCE=0.2


def plan(conn,item):
    row=order_store.order(conn,item,lock=True)
    if row["status"]!="queued":
        return {"state":row["status"],"processed":False}
    target=assets.layer(conn,row["bottle_code"],row["layer_no"])
    bottle=assets.bottle(conn,row["bottle_code"])
    history=conn.execute("SELECT * FROM scratch_examples ORDER BY reference").fetchall()
    scenario={**row,"span_mm":row["x_end"]-row["x_begin"],"packing":bottle["packing"]}
    try:
        result=robust_width.estimate(history,scenario)
    except ValueError as error:
        conn.execute("UPDATE scratch_orders SET status='keeper',keeper_reason=%s WHERE id=%s",(str(error),item))
        return {"state":"keeper","reason":str(error)}
    # 原估深（Theil-Sen 基线）原样保留在 reveal_mm；按填沙松紧实时取
    # 已归架未撤回预览的“实测-原估”中位数修正本单（无读数则修正为 0）。
    cal_rows = calibration.readings(conn, bottle["packing"])
    correction, basis = calibration.compute_correction(cal_rows)
    base = result["predicted_mm"]
    adjusted=round(max(0.0,base+correction),5)
    crossed=adjusted>target["thickness_mm"]-EDGE_CLEARANCE
    reason="predicted_reveal_crosses_color_layer" if crossed else None
    state="keeper" if crossed else "preview"
    conn.execute(
        "UPDATE scratch_orders SET status=%s,keeper_reason=%s,reveal_mm=%s,model_digest=%s,"
        "correction_mm=%s,adjusted_reveal_mm=%s,correction_basis=%s WHERE id=%s",
        (state,reason,base,result["digest"],correction,adjusted,Jsonb(basis),item),
    )
    return {"state":state,"reason":reason,"method":"Theil-Sen robust multi-feature regression",
            "layer_limit_mm":target["thickness_mm"]-EDGE_CLEARANCE,
            "correction_mm":correction,"adjusted_reveal_mm":adjusted,
            "correction_readings":len(basis),"correction_basis":basis,
            "correction":{"correction_mm":correction,"amount_mm":correction,
                          "adjusted_reveal_mm":adjusted,"basis":basis,"readings":basis},
            **result}
