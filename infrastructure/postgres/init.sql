CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS infrastructure_check (
    id BIGSERIAL PRIMARY KEY,
    service_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO infrastructure_check (service_name)
VALUES ('postgres-pgvector');

SELECT 'CREATE DATABASE n8n'
WHERE NOT EXISTS (
    SELECT FROM pg_database WHERE datname = 'n8n'
)\gexec