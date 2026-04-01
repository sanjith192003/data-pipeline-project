-- Step 1: Database and schemas
CREATE DATABASE IF NOT EXISTS PIPELINE_DB;
CREATE SCHEMA IF NOT EXISTS PIPELINE_DB.BRONZE;
CREATE SCHEMA IF NOT EXISTS PIPELINE_DB.SILVER;
CREATE SCHEMA IF NOT EXISTS PIPELINE_DB.GOLD;

-- Step 2: Bronze tables
USE DATABASE PIPELINE_DB;
USE SCHEMA BRONZE;

CREATE TABLE IF NOT EXISTS BRONZE.RAW_CSV_ORDERS (
    order_id      VARCHAR,
    customer_id   VARCHAR,
    product_id    VARCHAR,
    amount        VARCHAR,
    status        VARCHAR,
    region        VARCHAR,
    created_at    VARCHAR,
    _ingested_at  TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP,
    _source       VARCHAR DEFAULT 'csv_orders',
    _filename     VARCHAR
);

CREATE TABLE IF NOT EXISTS BRONZE.RAW_API_EVENTS (
    event_id      VARCHAR,
    user_id       VARCHAR,
    session_id    VARCHAR,
    page          VARCHAR,
    action        VARCHAR,
    device        VARCHAR,
    timestamp     VARCHAR,
    _ingested_at  TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP,
    _source       VARCHAR DEFAULT 'api_events'
);

CREATE TABLE IF NOT EXISTS BRONZE.RAW_SQLSRV1_CUSTOMERS (
    customer_id   VARCHAR,
    name          VARCHAR,
    email         VARCHAR,
    region        VARCHAR,
    tier          VARCHAR,
    updated_at    VARCHAR,
    _ingested_at  TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP,
    _source       VARCHAR DEFAULT 'sqlserver1'
);

CREATE TABLE IF NOT EXISTS BRONZE.RAW_SQLSRV2_PRODUCTS (
    product_id    VARCHAR,
    name          VARCHAR,
    category      VARCHAR,
    price         VARCHAR,
    stock         VARCHAR,
    updated_at    VARCHAR,
    _ingested_at  TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP,
    _source       VARCHAR DEFAULT 'sqlserver2'
);

CREATE TABLE IF NOT EXISTS BRONZE.PIPELINE_WATERMARKS (
    source_name    VARCHAR PRIMARY KEY,
    last_watermark TIMESTAMP_NTZ,
    updated_at     TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO BRONZE.PIPELINE_WATERMARKS VALUES
    ('csv_orders', '2024-01-01 00:00:00', CURRENT_TIMESTAMP),
    ('api_events', '2024-01-01 00:00:00', CURRENT_TIMESTAMP),
    ('sqlserver1', '2024-01-01 00:00:00', CURRENT_TIMESTAMP),
    ('sqlserver2', '2024-01-01 00:00:00', CURRENT_TIMESTAMP);

-- Step 3: Streams
CREATE OR REPLACE STREAM BRONZE.STREAM_CSV_ORDERS
    ON TABLE BRONZE.RAW_CSV_ORDERS APPEND_ONLY = TRUE;
CREATE OR REPLACE STREAM BRONZE.STREAM_API_EVENTS
    ON TABLE BRONZE.RAW_API_EVENTS APPEND_ONLY = TRUE;
CREATE OR REPLACE STREAM BRONZE.STREAM_SQLSRV1_CUSTOMERS
    ON TABLE BRONZE.RAW_SQLSRV1_CUSTOMERS APPEND_ONLY = FALSE;
CREATE OR REPLACE STREAM BRONZE.STREAM_SQLSRV2_PRODUCTS
    ON TABLE BRONZE.RAW_SQLSRV2_PRODUCTS APPEND_ONLY = FALSE;

-- Step 4: Silver tables
USE SCHEMA SILVER;

CREATE TABLE IF NOT EXISTS SILVER.STG_CSV_ORDERS (
    order_id       VARCHAR NOT NULL,
    customer_id    VARCHAR,
    product_id     VARCHAR,
    amount         DECIMAL(18,2),
    status         VARCHAR,
    region         VARCHAR,
    created_at_utc TIMESTAMP_NTZ,
    _ingested_at   TIMESTAMP_NTZ,
    _source        VARCHAR,
    _filename      VARCHAR,
    PRIMARY KEY (order_id)
);

CREATE TABLE IF NOT EXISTS SILVER.STG_API_EVENTS (
    event_id       VARCHAR NOT NULL,
    user_id        VARCHAR,
    session_id     VARCHAR,
    page           VARCHAR,
    action         VARCHAR,
    device         VARCHAR,
    event_ts       TIMESTAMP_NTZ,
    _ingested_at   TIMESTAMP_NTZ,
    _source        VARCHAR,
    PRIMARY KEY (event_id)
);

CREATE TABLE IF NOT EXISTS SILVER.STG_SQLSRV1_CUSTOMERS (
    customer_id    VARCHAR NOT NULL,
    name           VARCHAR,
    email          VARCHAR,
    region         VARCHAR,
    tier           VARCHAR,
    updated_at_utc TIMESTAMP_NTZ,
    _ingested_at   TIMESTAMP_NTZ,
    _source        VARCHAR,
    PRIMARY KEY (customer_id)
);

CREATE TABLE IF NOT EXISTS SILVER.STG_SQLSRV2_PRODUCTS (
    product_id     VARCHAR NOT NULL,
    name           VARCHAR,
    category       VARCHAR,
    price          DECIMAL(10,2),
    stock          INTEGER,
    updated_at_utc TIMESTAMP_NTZ,
    _ingested_at   TIMESTAMP_NTZ,
    _source        VARCHAR,
    PRIMARY KEY (product_id)
);

-- Step 5: Gold tables
USE SCHEMA GOLD;

CREATE TABLE IF NOT EXISTS GOLD.FCT_EVENTS_UNIFIED (
    event_key     VARCHAR NOT NULL,
    source_id     VARCHAR,
    user_key      VARCHAR,
    event_type    VARCHAR,
    event_value   DECIMAL(18,2),
    event_ts      TIMESTAMP_NTZ,
    region        VARCHAR,
    source_system VARCHAR,
    _ingested_at  TIMESTAMP_NTZ,
    PRIMARY KEY (event_key)
);

CREATE TABLE IF NOT EXISTS GOLD.DIM_CUSTOMERS (
    customer_sk   VARCHAR NOT NULL,
    customer_id   VARCHAR,
    name          VARCHAR,
    email         VARCHAR,
    region        VARCHAR,
    tier          VARCHAR,
    valid_from    TIMESTAMP_NTZ,
    valid_to      TIMESTAMP_NTZ,
    is_current    BOOLEAN,
    PRIMARY KEY (customer_sk)
);

CREATE TABLE IF NOT EXISTS GOLD.DIM_PRODUCTS (
    product_sk    VARCHAR NOT NULL,
    product_id    VARCHAR,
    name          VARCHAR,
    category      VARCHAR,
    price         DECIMAL(10,2),
    stock         INTEGER,
    _ingested_at  TIMESTAMP_NTZ,
    PRIMARY KEY (product_sk)
);