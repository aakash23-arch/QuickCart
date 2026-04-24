-- database/schema.sql

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS platforms (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    name text NOT NULL,
    slug text NOT NULL UNIQUE,
    logo_url text,
    base_url text,
    is_active boolean DEFAULT true
);

CREATE TABLE IF NOT EXISTS products (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    name text NOT NULL,
    canonical_name text NOT NULL UNIQUE,
    category text NOT NULL,
    image_url text,
    unit text
);

CREATE TABLE IF NOT EXISTS price_records (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id uuid REFERENCES products(id),
    platform_id uuid REFERENCES platforms(id),
    pincode text NOT NULL,
    price numeric NOT NULL,
    original_price numeric,
    in_stock boolean DEFAULT true,
    delivery_minutes integer,
    offer_text text,
    fetched_at timestamptz DEFAULT now(),
    source text
);

CREATE TABLE IF NOT EXISTS search_logs (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    query text NOT NULL,
    pincode text NOT NULL,
    results_count integer,
    created_at timestamptz DEFAULT now()
);

-- Indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_price_records_product_id ON price_records(product_id);
CREATE INDEX IF NOT EXISTS idx_price_records_platform_id ON price_records(platform_id);
CREATE INDEX IF NOT EXISTS idx_price_records_pincode ON price_records(pincode);
