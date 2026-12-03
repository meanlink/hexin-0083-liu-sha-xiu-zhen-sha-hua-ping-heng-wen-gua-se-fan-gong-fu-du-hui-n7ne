from core.errors import DomainError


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
    return row
