from domain import assets, order_store, robust_width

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
    crossed=result["predicted_mm"]>target["thickness_mm"]-EDGE_CLEARANCE
    reason="predicted_reveal_crosses_color_layer" if crossed else None
    state="keeper" if crossed else "preview"
    conn.execute("UPDATE scratch_orders SET status=%s,keeper_reason=%s,reveal_mm=%s,model_digest=%s WHERE id=%s",
                 (state,reason,result["predicted_mm"],result["digest"],item))
    return {"state":state,"reason":reason,"method":"Theil-Sen robust multi-feature regression",
            "layer_limit_mm":target["thickness_mm"]-EDGE_CLEARANCE,**result}
