CREATE TABLE customers (
    id    SERIAL PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE
);

CREATE TABLE products (
    id       SERIAL PRIMARY KEY,
    sku      TEXT NOT NULL UNIQUE,
    name     TEXT NOT NULL UNIQUE,
    max_qty  INTEGER NOT NULL CHECK (max_qty > 0)
);

CREATE TABLE orders (
    id             SERIAL PRIMARY KEY,
    file_hash      TEXT NOT NULL UNIQUE,
    customer_id    INTEGER REFERENCES customers(id),
    po_number      TEXT,
    order_date     DATE,
    status         TEXT NOT NULL
                   CHECK (status IN ('approved', 'needs_review', 'rejected')),
    issues         JSONB NOT NULL DEFAULT '[]',
    extracted      JSONB NOT NULL,
    source_text    TEXT NOT NULL,
    model          TEXT NOT NULL,
    input_tokens   INTEGER NOT NULL,
    output_tokens  INTEGER NOT NULL,
    latency_ms     INTEGER NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at    TIMESTAMPTZ,
    CHECK (status <> 'approved' OR customer_id IS NOT NULL)
);

CREATE TABLE order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    quantity    INTEGER NOT NULL CHECK (quantity > 0)
);

CREATE INDEX ON orders (status);
CREATE INDEX ON orders (customer_id, po_number);

INSERT INTO customers (name) VALUES
    ('Maple Grove Elementary'), ('Cedar Lake Academy'),
    ('Riverbend Middle School'), ('Northfield Learning Center'),
    ('Oak Hollow Preschool'), ('Stonebridge High School');

INSERT INTO products (sku, name, max_qty) VALUES
    ('KIT-101', 'Science Starter Kit', 200),
    ('KIT-102', 'Math Manipulatives Kit', 200),
    ('KIT-103', 'Reading Readiness Kit', 200),
    ('BOX-201', 'Grade 3 Curriculum Box', 100),
    ('BOX-202', 'Grade 4 Curriculum Box', 100),
    ('SUP-301', 'Dry Erase Marker Set', 500),
    ('SUP-302', 'Graph Paper Pad', 500),
    ('SUP-303', 'Safety Scissors Pack', 500);
