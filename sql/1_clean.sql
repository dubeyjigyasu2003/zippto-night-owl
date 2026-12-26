-- STEP 1: CLEAN THE ORDERS

-- 1. Load the raw file. created_at stays as text for now, because it mixes UTC and IST times.
CREATE OR REPLACE TABLE raw AS
SELECT * FROM read_csv('data/orders.csv', types = {'created_at': 'VARCHAR'});

-- 2. Fix the time and the city. Remove test orders and duplicates.
-- DISTINCT comes after the fixes: only then are both copies of an order exactly the same.
CREATE OR REPLACE TABLE clean AS
SELECT DISTINCT
    order_id, customer_id, store_id, status, gmv, discount, delivery_fee,
    promised_minutes, delivered_minutes,

    -- Times that end in Z are in UTC. India is 5 hours 30 minutes ahead.
    CASE WHEN created_at LIKE '%Z'
         THEN CAST(replace(created_at, 'Z', '') AS TIMESTAMP) + INTERVAL '5 hours 30 minutes'
         ELSE CAST(created_at AS TIMESTAMP)
    END AS ordered_at,

    -- trim() removes hidden spaces, such as ' bengaluru '.
    -- There is no ELSE on purpose: an unknown spelling becomes empty, and build.py stops.
    CASE WHEN lower(trim(city)) IN ('bengaluru', 'bangalore', 'blr') THEN 'Bengaluru'
         WHEN lower(trim(city)) IN ('mumbai', 'bombay')              THEN 'Mumbai'
         WHEN lower(trim(city)) IN ('gurugram', 'gurgaon')           THEN 'Gurugram'
         WHEN lower(trim(city)) IN ('hyderabad', 'hyd')              THEN 'Hyderabad'
    END AS city
FROM raw
WHERE NOT is_test;

-- 3. Refunds are extra rows with a negative GMV, named '<order_id>-R'. Put them in their own table.
CREATE OR REPLACE TABLE refunds AS
SELECT replace(order_id, '-R', '') AS order_id, -gmv AS refund_amount
FROM clean
WHERE status = 'REFUNDED';
