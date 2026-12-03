from core.errors import DomainError


def bottle(conn,code,*,lock=False):
    query="SELECT * FROM sand_bottles WHERE code=%s"
    if lock:
        query+=" FOR UPDATE"
    row=conn.execute(query,(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Sand art bottle not found")
    return row


def layer(conn,code,index):
    row=conn.execute("SELECT * FROM sand_layers WHERE bottle_code=%s AND layer_no=%s",(code,index)).fetchone()
    if row is None:
        raise DomainError(404,"Shade layer not found on this bottle")
    return row


def detail(conn,code):
    row=bottle(conn,code)
    row["layers"]=conn.execute("SELECT * FROM sand_layers WHERE bottle_code=%s ORDER BY layer_no",(code,)).fetchall()
    return row


def rack(conn,code):
    row=conn.execute("SELECT * FROM art_racks WHERE code=%s",(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Bottle display rack not found")
    return row
