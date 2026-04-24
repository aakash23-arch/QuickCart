-- database/phase3_schema.sql

CREATE TABLE IF NOT EXISTS price_alerts (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    email text NOT NULL,
    product_id uuid REFERENCES products(id),
    platform_id uuid REFERENCES platforms(id),
    target_price numeric NOT NULL,
    pincode text NOT NULL,
    is_active boolean DEFAULT true,
    created_at timestamptz DEFAULT now(),
    triggered_at timestamptz
);

-- Indexes for alerts and optimizations
CREATE INDEX IF NOT EXISTS idx_price_alerts_email ON price_alerts(email, is_active);
CREATE INDEX IF NOT EXISTS idx_price_records_product_pincode_time ON price_records(product_id, pincode, fetched_at DESC);
CREATE INDEX IF NOT EXISTS idx_price_records_platform_pincode_time ON price_records(platform_id, pincode, fetched_at DESC);
CREATE INDEX IF NOT EXISTS idx_products_canonical ON products(canonical_name);
CREATE INDEX IF NOT EXISTS idx_search_logs_time ON search_logs(created_at DESC);

-- Materialized View
CREATE MATERIALIZED VIEW IF NOT EXISTS latest_prices_by_platform AS
SELECT product_id, platform_id, pincode, price, delivery_minutes, fetched_at
FROM price_records pr1
WHERE fetched_at = (
    SELECT MAX(fetched_at)
    FROM price_records pr2
    WHERE pr1.product_id = pr2.product_id 
    AND pr1.platform_id = pr2.platform_id 
    AND pr1.pincode = pr2.pincode
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_latest_prices_unique ON latest_prices_by_platform(product_id, platform_id, pincode);
