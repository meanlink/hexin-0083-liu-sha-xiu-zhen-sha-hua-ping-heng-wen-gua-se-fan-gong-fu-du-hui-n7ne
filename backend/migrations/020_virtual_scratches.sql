CREATE TABLE scratch_orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference text NOT NULL UNIQUE,
    bottle_code text NOT NULL,
    layer_no integer NOT NULL,
    x_begin integer NOT NULL CHECK(x_begin BETWEEN 0 AND 86),
    x_end integer NOT NULL CHECK(x_end BETWEEN 4 AND 90 AND x_end-x_begin BETWEEN 4 AND 40),
    strength integer NOT NULL CHECK(strength BETWEEN 2 AND 40),
    repeats integer NOT NULL CHECK(repeats BETWEEN 1 AND 5),
    starter bigint NOT NULL REFERENCES users,
    job_id bigint UNIQUE REFERENCES jobs,
    status text NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','preview','checked','keeper','racked')),
    reveal_mm double precision CHECK(reveal_mm>=0),
    model_digest text,
    keeper_reason text,
    FOREIGN KEY(bottle_code,layer_no) REFERENCES sand_layers
);
CREATE UNIQUE INDEX one_open_sand_review ON scratch_orders(bottle_code) WHERE status<>'racked';
