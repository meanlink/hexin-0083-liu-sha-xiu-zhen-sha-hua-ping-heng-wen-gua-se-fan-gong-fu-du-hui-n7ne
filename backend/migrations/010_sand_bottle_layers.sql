CREATE TABLE art_racks (
    code text PRIMARY KEY,
    shelf_label text NOT NULL,
    keeper_only boolean NOT NULL
);
CREATE TABLE sand_bottles (
    code text PRIMARY KEY,
    title text NOT NULL,
    home_rack text NOT NULL REFERENCES art_racks,
    current_rack text REFERENCES art_racks,
    packing text NOT NULL CHECK(packing IN ('compact','loose'))
);
CREATE TABLE sand_layers (
    bottle_code text NOT NULL REFERENCES sand_bottles,
    layer_no integer NOT NULL CHECK(layer_no BETWEEN 1 AND 8),
    shade text NOT NULL,
    thickness_mm double precision NOT NULL CHECK(thickness_mm BETWEEN 0.6 AND 8),
    PRIMARY KEY(bottle_code,layer_no)
);
CREATE TABLE scratch_examples (
    reference text PRIMARY KEY,
    strength integer NOT NULL CHECK(strength BETWEEN 2 AND 40),
    repeats integer NOT NULL CHECK(repeats BETWEEN 1 AND 5),
    span_mm integer NOT NULL CHECK(span_mm BETWEEN 4 AND 40),
    packing text NOT NULL CHECK(packing IN ('compact','loose')),
    reveal_mm double precision NOT NULL CHECK(reveal_mm BETWEEN 0 AND 12)
);
