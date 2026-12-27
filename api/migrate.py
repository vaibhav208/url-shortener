"""Create the database tables. Safe to run more than once."""

import os

import psycopg

SCHEMA = """
CREATE TABLE IF NOT EXISTS links (
    code       text PRIMARY KEY,
    url        text NOT NULL,
    title      text,
    clicks     bigint NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now()
)
"""

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    conn.execute(SCHEMA)

print("Migration complete")
