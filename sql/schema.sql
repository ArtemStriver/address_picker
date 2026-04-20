CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE IF NOT EXISTS addresses (
    id           BIGSERIAL PRIMARY KEY,
    region       TEXT,
    district     TEXT,
    city         TEXT,
    street       TEXT,
    house        TEXT,
    full_address TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_addr_trgm
    ON addresses USING GIN (full_address gin_trgm_ops);
