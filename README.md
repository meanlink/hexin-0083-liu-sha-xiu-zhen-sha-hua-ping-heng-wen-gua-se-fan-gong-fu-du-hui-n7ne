# 留沙 · 袖珍沙画瓶横纹刮色返工幅度回归

青岚沙画课把不同色层的样瓶放在分阶展示架上。学员以前画一段虚拟刮线请老师估露色量，偶然的异常观测会抬高预计深度，越过当前色层的样瓶也可能误归普通阶位。留沙按模拟刮线拟合露色深度，检查局部预览，把正常返工瓶和可能越层的瓶送回各自阶位。色层、读数和工具档位均为合成课堂材料。

```sh
cp .env.example .env
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:18512/health
docker compose exec -T backend python -m scripts.seed_demo
```

网关、API、数据库端口是 18512、19512、18012，接口契约见 `/openapi.json`。Nginx、FastAPI、worker、PostgreSQL、Redis 五项探活。JWT、数据库、端口、seed 开关由 `.env` 配置。

| 角色 | 演示密码 | 工作 |
|---|---|---|
| operator | `operator-hexin-demo` | 取瓶、登记虚拟刮线与局部预览 |
| admin | `admin-hexin-demo` | 核对越层风险并登记展示或隔离阶 |
| viewer | `viewer-hexin-demo` | 查沙瓶色层、预览及阶位 |

## 沙画课堂

1. 11:00，取 `BOTTLE-ORCH`，表层赭石厚 3.2 mm，登记 19–34 mm 局部横纹。
2. 虚拟档位 9、重复 1 遍，后台估计露色深度，小于现层厚度扣除 0.2 mm 的边界。
3. 局部预览读得 1.6 mm 且没有看见底色，独立管理员将瓶归还原展示阶。
4. 另一件 `BOTTLE-SEA` 的较大模拟返工落在下一层，系统将它送阶位管理员，不允许普通预览覆盖判断。
5. 原展示阶拒绝，管理员登记 `RACK-KEEP`，可在阶位清单看到实瓶去处。

Theil–Sen 多特征模型从 96 个训练例抽样局部解、取系数空间的中位估计，另 24 个样本算误差中位数。参数为模拟下笔强度、遍数、横向跨度与填沙密实分类，历史会混入少量异常，据此核对鲁棒误差和偏差分解。`/bottles`、`/racks` 查档，`/scratch-orders` 承接计算、实测预览、错录撤回与归架。四组 SQL 定义瓶层、虚拟刮线、凭证及阶位回执。本地可使用 `backend/requirements.txt`、`uvicorn main:app` 和 `python -m core.queue_worker`。许可证见 `LICENSE`。

## 松沙瓶露色深度的中位数修正

刮横纹时松沙（`packing='loose'`）瓶的露色深度常估浅。系统按填沙松紧分类，取**已归架且未撤回**的局部预览读数，以 `实测深度(stripe_proofs.observed_mm) − 原估深(scratch_orders.reveal_mm)` 为样本，逐分类取中位数 `correction_mm`，叠加到新单的原估深上得到 `adjusted_reveal_mm`，越层判定改用修正后深度（仍扣 `0.2 mm` 边界）。某分类没有可用读数时修正量为 0，沿用原估深。修正量与读数依据随单返回，并在归架时冻结进 `rack_returns.correction_mm/correction_basis`。

- `GET /calibrations`、`GET /calibrations/{packing}`：各松紧分类的实时修正量、读数条数与逐条依据（`state` 为重算状态机）。
- `POST /scratch-orders/{id}/preview/withdraw`（操作员/管理员，可带 `{"reason": "..."}`，亦接受无请求体；别名 `POST /scratch-orders/{id}/withdraw`、`DELETE /scratch-orders/{id}/preview`、`POST /stripe-proofs/{id}/withdraw`）：撤回错录预览。原实测行与 `observed_mm` 原样保留，仅置 `withdrawn_at/withdrawn_by/withdraw_reason`，读数随即移出修正样本，并为该分类登记一次 `recalibrate_packing` 重算作业。
- 重算刷新分类修正量，并把同类**未归架**单的 `correction_mm/adjusted_reveal_mm/correction_basis` 重算一遍；尚无预览的预测单按新修正重新判定越层，已有实测预览的单路由以实测为准——实测越层仍送 `RACK-KEEP` 隔离阶，重算不会把 `keeper` 降回普通阶。
- `POST /calibrations/{packing}/recalculate`（别名 `/recalc`、`/recompute`，返回 202 与 `job_id`）：重算/失败重试入口；`POST /calibrations/{packing}/run`（别名 `/recalculate/run`）在请求内同步执行重算，便于无 worker 时确定性收敛。作业失败会把分类置为 `failed` 并记录 `recalc_error`，可再次调用重试。
- 撤回与归架并发时由行锁与重算状态门控线性化：归架先提交的单沿用归架瞬间的原判据（冻结快照不被后续撤回/重算回改）；撤回先提交则归架请求在不持有订单锁的情况下等待重算收敛后再用新修正归架。重算失败或超时归架返回 409 并提示重试，等候的瓶 `sand_bottles.current_rack` 保持 `NULL`（留在架外），重试成功后即可归架。
- `GET /scratch-orders/{id}` 的 `rack_return`（含 `correction_mm`、`correction_basis`/`correction_readings`）与 `rack_correction`、`GET /scratch-orders/{id}/calibration` 的 `rack_snapshot`，可核对该单归架时实际采用的修正量和全部读数；`proof.withdrawn` 标示被撤回的错录预览。
