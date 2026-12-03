from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import calibration, intake, order_store, previews, racks
from domain.contracts import CheckIn, ReturnIn, ScratchIn, WithdrawIn

router=APIRouter(prefix="/scratch-orders",tags=["Virtual color reveal and supervised rack return"])


@router.post("",status_code=202)
def create(body: ScratchIn,user=Depends(allow("operator"))):
    with transaction() as conn:
        return intake.create(conn,body,user["id"])


@router.get("/{item}")
def detail(item: int,_=Depends(allow())):
    with transaction() as conn:
        return order_store.detail(conn,item)


@router.get("/{item}/calibration")
def calibration_of_order(item: int,_=Depends(allow())):
    with transaction() as conn:
        row=order_store.order(conn,item)
        bottle=conn.execute("SELECT packing FROM sand_bottles WHERE code=%s",(row["bottle_code"],)).fetchone()
        view=calibration.live_view(conn,bottle["packing"])
        rack_return=conn.execute("SELECT correction_mm, correction_basis, returned_at FROM rack_returns WHERE order_id=%s",(item,)).fetchone()
        return {"order_id":item,"packing":bottle["packing"],"calibration":view,
                "applied_correction_mm":float(row["correction_mm"] or 0),
                "applied_basis":row["correction_basis"] or [],
                "rack_snapshot": None if rack_return is None else {
                    "correction_mm":float(rack_return["correction_mm"] or 0),
                    "readings":rack_return["correction_basis"] or [],
                    "returned_at":rack_return["returned_at"].isoformat() if rack_return["returned_at"] else None,
                }}


@router.post("/{item}/preview")
def preview(item: int,body: CheckIn,user=Depends(allow("operator"))):
    with transaction() as conn:
        return previews.observe(conn,order_store.order(conn,item,lock=True),body,user["id"])


@router.post("/{item}/preview/withdraw")
def withdraw_preview(item: int,body: WithdrawIn | None=None,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return previews.withdraw(conn,order_store.order(conn,item,lock=True),body,user["id"])


@router.post("/{item}/preview/retract")
def retract_preview(item: int,body: WithdrawIn | None=None,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return previews.withdraw(conn,order_store.order(conn,item,lock=True),body,user["id"])


@router.post("/{item}/withdraw")
def withdraw_order_preview(item: int,body: WithdrawIn | None=None,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return previews.withdraw(conn,order_store.order(conn,item,lock=True),body,user["id"])


@router.delete("/{item}/preview")
def delete_preview(item: int,user=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return previews.withdraw(conn,order_store.order(conn,item,lock=True),None,user["id"])


@router.post("/{item}/rack")
def return_to_rack(item: int,body: ReturnIn,user=Depends(allow("admin"))):
    with transaction() as conn:
        # 先在不持有订单行锁的情况下等同类撤回重算收敛，避免与重算更新形成锁等待环。
        plain=order_store.order(conn,item)
        bottle=conn.execute("SELECT packing FROM sand_bottles WHERE code=%s",(plain["bottle_code"],)).fetchone()
        calibration.wait_settled(conn,bottle["packing"])
        row=order_store.order(conn,item,lock=True)
        return racks.return_bottle(conn,row,body,user["id"])
