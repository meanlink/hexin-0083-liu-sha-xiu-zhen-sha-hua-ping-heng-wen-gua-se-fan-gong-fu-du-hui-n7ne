from core.errors import DomainError
from core.jobs import enqueue
from domain import assets
from domain.contracts import ScratchIn


def create(conn,body: ScratchIn,actor):
    bottle=assets.bottle(conn,body.bottle_code,lock=True)
    assets.layer(conn,body.bottle_code,body.layer_no)
    if bottle["current_rack"]!=bottle["home_rack"]:
        raise DomainError(409,"Take the bottle from its ordinary home rack for stripe review")
    item=conn.execute("INSERT INTO scratch_orders(reference,bottle_code,layer_no,x_begin,x_end,strength,repeats,starter) "
                      "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                      (body.reference,body.bottle_code,body.layer_no,body.x_begin,body.x_end,body.strength,body.repeats,actor)
                      ).fetchone()
    conn.execute("UPDATE sand_bottles SET current_rack=NULL WHERE code=%s",(body.bottle_code,))
    job=enqueue(conn,"estimate_sand_reveal",{"order_id":item["id"]})
    conn.execute("UPDATE scratch_orders SET job_id=%s WHERE id=%s",(job["id"],item["id"]))
    return {"order_id":item["id"],"job_id":job["id"]}
