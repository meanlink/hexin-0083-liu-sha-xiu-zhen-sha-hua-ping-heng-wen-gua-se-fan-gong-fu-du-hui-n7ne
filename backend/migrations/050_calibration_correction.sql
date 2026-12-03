-- 050: 按填沙松紧（packing）的实测-原估中位数修正，错录预览撤回与重算状态机
ALTER TABLE stripe_proofs
    ADD COLUMN IF NOT EXISTS withdrawn_at timestamptz,
    ADD COLUMN IF NOT EXISTS withdrawn_by bigint REFERENCES users,
    ADD COLUMN IF NOT EXISTS withdraw_reason text;

-- 原估深始终保留在 scratch_orders.reveal_mm（Theil-Sen 基线预测）；
-- correction_mm 为本单采用的分类修正量，adjusted_reveal_mm 为修正后深度。
ALTER TABLE scratch_orders
    ADD COLUMN IF NOT EXISTS correction_mm double precision NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS adjusted_reveal_mm double precision,
    ADD COLUMN IF NOT EXISTS correction_basis jsonb;

-- 归架时冻结的修正量与读数依据，撤回/重算不回改已归架单。
ALTER TABLE rack_returns
    ADD COLUMN IF NOT EXISTS correction_mm double precision NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS correction_basis jsonb NOT NULL DEFAULT '[]'::jsonb;

CREATE TABLE IF NOT EXISTS packing_calibrations (
    packing text PRIMARY KEY CHECK (packing IN ('compact','loose')),
    correction_mm double precision NOT NULL DEFAULT 0,
    reading_count integer NOT NULL DEFAULT 0,
    basis jsonb NOT NULL DEFAULT '[]'::jsonb,
    -- ready：修正量可用于新单与归架判据；pending：撤回已登记，重算待办/进行中；failed：重算失败，可重试
    recalc_state text NOT NULL DEFAULT 'ready'
        CHECK (recalc_state IN ('ready','pending','failed')),
    recalc_error text,
    recalc_job_id bigint REFERENCES jobs,
    recalc_attempt integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

INSERT INTO packing_calibrations (packing) VALUES ('compact'), ('loose')
ON CONFLICT (packing) DO NOTHING;
