CREATE TABLE rack_returns (
    order_id bigint PRIMARY KEY REFERENCES scratch_orders,
    rack_code text NOT NULL REFERENCES art_racks,
    disposition text NOT NULL CHECK(disposition IN ('home','keeper')),
    registrar bigint NOT NULL REFERENCES users,
    note text NOT NULL,
    returned_at timestamptz NOT NULL DEFAULT now()
);
