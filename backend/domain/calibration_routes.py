from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import calibration, order_store, previews
from domain.contracts import WithdrawIn

router = APIRouter(prefix="/calibrations", tags=["Packing correction calibration"])


@router.get("")
def list_calibrations(_user=Depends(allow())):
    with transaction() as conn:
        return calibration.list_states(conn)


@router.get("/{packing}")
def get_calibration(packing: str, _user=Depends(allow())):
    with transaction() as conn:
        return calibration.live_view(conn, packing)


@router.post("/{packing}/recalculate", status_code=202)
def request_recalculate(packing: str, _user=Depends(allow("operator", "admin"))):
    """登记一次重算并入队 worker；重算失败后可再次调用本端点重试。"""
    with transaction() as conn:
        job_id = calibration.request_recalculation(conn, packing)
        return {"packing": packing, "state": "pending", "job_id": job_id}


@router.post("/{packing}/recalc", status_code=202)
def request_recalc_alias(packing: str, user=Depends(allow("operator", "admin"))):
    return request_recalculate(packing, user)


@router.post("/{packing}/recompute", status_code=202)
def request_recompute_alias(packing: str, user=Depends(allow("operator", "admin"))):
    return request_recalculate(packing, user)


@router.post("/{packing}/run")
def run_recalculation(packing: str, _user=Depends(allow("operator", "admin"))):
    """同步执行重算（也用于重算失败后的确定性重试），返回最新修正量与读数依据。"""
    with transaction() as conn:
        return calibration.recalculate(conn, packing)


@router.post("/{packing}/recalculate/run")
def run_recalculation_alias(packing: str, user=Depends(allow("operator", "admin"))):
    return run_recalculation(packing, user)


proof_router = APIRouter(tags=["Preview withdrawal"])


@proof_router.post("/stripe-proofs/{item}/withdraw")
def withdraw_proof(item: int, body: WithdrawIn | None = None,
                   _user=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return previews.withdraw(conn, order_store.order(conn, item, lock=True), body, _user["id"])


@proof_router.post("/stripe-proofs/{item}/retract")
def retract_proof(item: int, body: WithdrawIn | None = None,
                  user=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return previews.withdraw(conn, order_store.order(conn, item, lock=True), body, user["id"])
