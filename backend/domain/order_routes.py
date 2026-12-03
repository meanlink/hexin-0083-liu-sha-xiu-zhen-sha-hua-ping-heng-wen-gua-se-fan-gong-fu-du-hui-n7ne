from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import intake, order_store, previews, racks
from domain.contracts import CheckIn, ReturnIn, ScratchIn

router=APIRouter(prefix="/scratch-orders",tags=["Virtual color reveal and supervised rack return"])


@router.post("",status_code=202)
def create(body: ScratchIn,user=Depends(allow("operator"))):
    with transaction() as conn:
        return intake.create(conn,body,user["id"])


@router.get("/{item}")
def detail(item: int,_=Depends(allow())):
    with transaction() as conn:
        return order_store.detail(conn,item)


@router.post("/{item}/preview")
def preview(item: int,body: CheckIn,user=Depends(allow("operator"))):
    with transaction() as conn:
        return previews.observe(conn,order_store.order(conn,item,lock=True),body,user["id"])


@router.post("/{item}/rack")
def return_to_rack(item: int,body: ReturnIn,user=Depends(allow("admin"))):
    with transaction() as conn:
        return racks.return_bottle(conn,order_store.order(conn,item,lock=True),body,user["id"])
