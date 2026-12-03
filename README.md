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

Theil–Sen 多特征模型从 96 个训练例抽样局部解、取系数空间的中位估计，另 24 个样本算误差中位数。参数为模拟下笔强度、遍数、横向跨度与填沙密实分类，历史会混入少量异常，据此核对鲁棒误差和偏差分解。`/bottles`、`/racks` 查档，`/scratch-orders` 承接计算、实测预览和归架。四组 SQL 定义瓶层、虚拟刮线、凭证及阶位回执。本地可使用 `backend/requirements.txt`、`uvicorn main:app` 和 `python -m core.queue_worker`。许可证见 `LICENSE`。
