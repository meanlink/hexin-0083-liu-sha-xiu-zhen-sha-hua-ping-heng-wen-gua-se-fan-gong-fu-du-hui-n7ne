"""按填沙松紧（packing）累计“实测深度 - 原估深”的中位数修正。

读数来源是已经归架（scratch_orders.status='racked'）且未被撤回的局部预览。
撤回错录预览只给 stripe_proofs 打撤回标记、保留原实测行，并为该松紧分类
登记一次重算；重算刷新分类修正量与同类未归架单的修正后估计。
"""
import statistics
import time

from psycopg.types.json import Jsonb

from core.errors import DomainError
from core.jobs import enqueue

PACKINGS = ("compact", "loose")

# 归架判据等待重算收敛的最长时间（秒）与轮询间隔。
# 上限短于网关 30s 代理读超时：重算卡住时归架请求先收到可重试的 409。
WAIT_TIMEOUT_SECONDS = 20.0
WAIT_INTERVAL_SECONDS = 0.05


def _iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


def readings(conn, packing):
    """该松紧分类下、已归架且未撤回的预览读数（含原估深与差值）。"""
    return conn.execute(
        """
        SELECT p.order_id AS order_id,
               o.reference AS reference,
               o.bottle_code AS bottle_code,
               o.reveal_mm AS estimate_mm,
               p.observed_mm AS observed_mm,
               (p.observed_mm - o.reveal_mm) AS delta_mm,
               p.checked_at AS checked_at
          FROM stripe_proofs p
          JOIN scratch_orders o ON o.id = p.order_id
          JOIN sand_bottles b ON b.code = o.bottle_code
         WHERE b.packing = %s
           AND o.status = 'racked'
           AND p.withdrawn_at IS NULL
         ORDER BY p.checked_at, p.order_id
        """,
        (packing,),
    ).fetchall()


def basis_of(rows):
    return [
        {
            "order_id": row["order_id"],
            "reference": row["reference"],
            "bottle_code": row["bottle_code"],
            "estimate_mm": float(row["estimate_mm"]),
            "observed_mm": float(row["observed_mm"]),
            "delta_mm": round(float(row["delta_mm"]), 6),
            "checked_at": _iso(row["checked_at"]),
        }
        for row in rows
    ]


def compute_correction(rows):
    """返回 (中位数修正量, 读数依据)。没有可用读数时修正量为 0、依据为空。"""
    deltas = [float(row["delta_mm"]) for row in rows]
    if not deltas:
        return 0.0, []
    return float(statistics.median(deltas)), basis_of(rows)


def state_row(conn, packing, *, lock=False):
    if packing not in PACKINGS:
        raise DomainError(404, f"Unknown sand packing grade: {packing}")
    sql = "SELECT * FROM packing_calibrations WHERE packing=%s"
    if lock:
        sql += " FOR UPDATE"
    row = conn.execute(sql, (packing,)).fetchone()
    if row is None:
        conn.execute("INSERT INTO packing_calibrations(packing) VALUES (%s) ON CONFLICT DO NOTHING",
                     (packing,))
        row = conn.execute("SELECT * FROM packing_calibrations WHERE packing=%s", (packing,)).fetchone()
    return row


def state_view(row):
    if row is None:
        return None
    return {
        "packing": row["packing"],
        "correction_mm": float(row["correction_mm"]),
        "reading_count": row["reading_count"],
        "basis": row["basis"] or [],
        "readings": row["basis"] or [],
        "state": row["recalc_state"],
        "recalc_state": row["recalc_state"],
        "recalc_error": row["recalc_error"],
        "recalc_job_id": row["recalc_job_id"],
        "recalc_attempt": row["recalc_attempt"],
        "updated_at": _iso(row["updated_at"]),
    }


def live_view(conn, packing):
    """当前分类的实时修正视图：修正量与读数依据直接由在架读数计算，
    撤回标记立即生效；重算状态/作业/错误来自 packing_calibrations 注册表。"""
    registry = state_row(conn, packing)
    rows = readings(conn, packing)
    correction, basis = compute_correction(rows)
    view = state_view(registry)
    view["correction_mm"] = correction
    view["reading_count"] = len(rows)
    view["basis"] = basis
    view["readings"] = basis
    return view


def list_states(conn):
    return [live_view(conn, packing) for packing in PACKINGS]


def request_recalculation(conn, packing):
    """撤回后登记一次重算并（合并排队中的同类任务）入队 worker 作业。"""
    state_row(conn, packing, lock=True)
    conn.execute(
        "UPDATE packing_calibrations SET recalc_state='pending', recalc_error=NULL, updated_at=now() "
        "WHERE packing=%s",
        (packing,),
    )
    queued = conn.execute(
        "SELECT id FROM jobs WHERE kind='recalibrate_packing' AND status='queued' "
        "AND payload->>'packing'=%s ORDER BY id DESC LIMIT 1",
        (packing,),
    ).fetchone()
    if queued is not None:
        job_id = queued["id"]
    else:
        job = enqueue(conn, "recalibrate_packing", {"packing": packing, "trigger": "withdraw"})
        job_id = job["id"]
    conn.execute("UPDATE packing_calibrations SET recalc_job_id=%s, updated_at=now() WHERE packing=%s",
                 (job_id, packing))
    return job_id


def mark_failed(conn, packing, error):
    if packing not in PACKINGS:
        return
    conn.execute(
        "UPDATE packing_calibrations SET recalc_state='failed', recalc_error=%s, updated_at=now() "
        "WHERE packing=%s",
        (str(error)[:500], packing),
    )


def recalculate(conn, packing):
    """重算某松紧分类的修正量，并刷新同类未归架单的修正后估计。

    已带局部预览实测的单，路由以实测为准（越层仍送隔离阶），只更新修正字段；
    尚无预览的预测单按新修正量重新判定是否越层。
    """
    from domain.planning import EDGE_CLEARANCE

    state_row(conn, packing, lock=True)
    rows = readings(conn, packing)
    correction, basis = compute_correction(rows)

    orders = conn.execute(
        """
        SELECT o.id, o.status, o.reveal_mm, o.correction_mm,
               l.thickness_mm AS layer_thickness,
               EXISTS (SELECT 1 FROM stripe_proofs p WHERE p.order_id = o.id) AS has_proof
          FROM scratch_orders o
          JOIN sand_bottles b ON b.code = o.bottle_code
          JOIN sand_layers l ON (l.bottle_code, l.layer_no) = (o.bottle_code, o.layer_no)
         WHERE b.packing = %s
           AND o.status <> 'racked'
        """,
        (packing,),
    ).fetchall()

    refreshed = 0
    for order in orders:
        if order["reveal_mm"] is None:
            continue
        base = float(order["reveal_mm"])
        adjusted = round(max(0.0, base + correction), 5)
        conn.execute(
            "UPDATE scratch_orders SET correction_mm=%s, adjusted_reveal_mm=%s, correction_basis=%s "
            "WHERE id=%s AND status <> 'racked'",
            (correction, adjusted, Jsonb(basis), order["id"]),
        )
        if not order["has_proof"]:
            crossed = adjusted > float(order["layer_thickness"]) - EDGE_CLEARANCE
            new_status = "keeper" if crossed else "preview"
            reason = "predicted_reveal_crosses_color_layer" if crossed else None
            conn.execute(
                "UPDATE scratch_orders SET status=%s, keeper_reason=%s WHERE id=%s AND status <> 'racked'",
                (new_status, reason, order["id"]),
            )
        refreshed += 1

    conn.execute(
        "UPDATE packing_calibrations "
        "SET correction_mm=%s, reading_count=%s, basis=%s, recalc_state='ready', "
        "recalc_error=NULL, recalc_attempt=recalc_attempt+1, updated_at=now() "
        "WHERE packing=%s",
        (correction, len(rows), Jsonb(basis), packing),
    )
    return {
        "packing": packing,
        "correction_mm": correction,
        "reading_count": len(rows),
        "basis": basis,
        "state": "ready",
        "refreshed_orders": refreshed,
    }


def wait_settled(conn, packing, *, timeout=WAIT_TIMEOUT_SECONDS):
    """归架前等待该分类的撤回重算收敛。

    成功返回最新状态；重算失败抛 409（可重试，瓶仍在架外）；超时抛 409。
    等待期间不持有订单行锁，避免与重算更新互相阻塞。
    """
    deadline = time.monotonic() + timeout
    last_error = None
    while True:
        state = state_row(conn, packing)
        view = state_view(state)
        job = None
        if state["recalc_job_id"] is not None:
            job = conn.execute(
                "SELECT status, error FROM jobs WHERE id=%s", (state["recalc_job_id"],)
            ).fetchone()
        if state["recalc_state"] == "ready":
            return view
        if state["recalc_state"] == "failed":
            detail = state["recalc_error"] or (job["error"] if job else None) or "recalculation failed"
            raise DomainError(
                409,
                f"Packing {packing} correction recalculation failed: {detail}. "
                "Retry the recalculation before returning the bottle to a rack.",
            )
        if job is not None and job["status"] == "failed":
            mark_failed(conn, packing, job["error"] or "recalculation job failed")
            raise DomainError(
                409,
                f"Packing {packing} correction recalculation failed: {job['error']}; "
                "retry the recalculation before returning the bottle to a rack.",
            )
        last_error = state["recalc_state"]
        if time.monotonic() >= deadline:
            raise DomainError(
                409,
                f"Packing {packing} correction recalculation has not settled ({last_error}); "
                "retry the rack after recalculation finishes.",
            )
        time.sleep(WAIT_INTERVAL_SECONDS)
