from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import assets

router=APIRouter(tags=["Sand bottle and shelf collections"])


@router.get("/bottles/{code}")
def detail(code: str,_=Depends(allow())):
    with transaction() as conn:
        return assets.detail(conn,code)


@router.get("/racks/{code}")
def rack(code: str,_=Depends(allow())):
    with transaction() as conn:
        row=assets.rack(conn,code)
        row["contents"]=conn.execute("SELECT code,title FROM sand_bottles WHERE current_rack=%s ORDER BY code",(code,)).fetchall()
        return row
