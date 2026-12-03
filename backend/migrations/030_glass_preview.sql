CREATE TABLE stripe_proofs (
    order_id bigint PRIMARY KEY REFERENCES scratch_orders,
    observed_mm double precision NOT NULL CHECK(observed_mm BETWEEN 0 AND 12),
    lower_shade_visible boolean NOT NULL,
    observer bigint NOT NULL REFERENCES users,
    checked_at timestamptz NOT NULL DEFAULT now()
);
