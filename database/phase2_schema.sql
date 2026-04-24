-- database/phase2_schema.sql

CREATE TABLE IF NOT EXISTS cron_logs (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    run_at timestamptz NOT NULL,
    platform text,
    products_fetched integer,
    errors_count integer,
    error_details text,
    duration_ms integer,
    status text,
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS unmatched_products (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    platform text NOT NULL,
    scraped_name text NOT NULL,
    pincode text NOT NULL,
    first_seen timestamptz DEFAULT now(),
    last_seen timestamptz DEFAULT now(),
    count integer DEFAULT 1,
    created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS pincode_frequency (
    pincode text PRIMARY KEY,
    search_count integer DEFAULT 1,
    last_updated timestamptz DEFAULT now()
);
