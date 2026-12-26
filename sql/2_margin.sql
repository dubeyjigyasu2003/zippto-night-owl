-- STEP 2: ONE ROW FOR EACH DELIVERED ORDER, WITH ITS MARGIN
-- Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - night store cost
-- The costs come from cost_sheet.json and cost_rider_by_hour.csv.

CREATE OR REPLACE TABLE orders AS
SELECT
    o.order_id, o.customer_id, o.store_id, o.city, o.gmv, o.discount,

    -- When was the order placed?
    CAST(o.ordered_at AS DATE)      AS order_date,
    hour(o.ordered_at)              AS order_hour,
    order_hour < 4                  AS is_night,
    order_date >= '2026-09-28'      AS since_launch,
    -- Week 1 starts on 3 August. Night delivery starts in week 9.
    date_diff('day', DATE '2026-08-03', order_date) // 7 + 1 AS week_no,
    CAST(date_trunc('week', order_date) AS DATE)             AS week_start,   -- the Monday of that week
    CASE WHEN order_hour < 4  THEN '00-04 Night'
         WHEN order_hour < 12 THEN '04-12 Morning'
         WHEN order_hour < 17 THEN '12-17 Afternoon'
         WHEN order_hour < 22 THEN '17-22 Evening'
         ELSE                      '22-24 Late evening'
    END AS hour_band,
    CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS period,

    -- What else do we need to know about it?
    e.experiment_group,
    coalesce(r.refund_amount, 0)               AS refund_amount,
    o.delivered_minutes <= o.promised_minutes  AS on_time,

    -- The margin, one step at a time
    0.22 * (o.gmv - o.discount)     AS goods_margin,
    o.delivery_fee,
    c.rider_cost_per_order          AS rider_cost,
    7                               AS packaging_cost,
    goods_margin + o.delivery_fee - rider_cost - packaging_cost AS margin_before_store,
    -- A night store costs Rs 2,300 a night. Its orders of that night share the cost equally.
    CASE WHEN is_night
         THEN 2300 / count(*) OVER (PARTITION BY o.store_id, order_date, is_night)
         ELSE 0
    END AS store_cost,
    margin_before_store - store_cost AS margin
FROM clean o
JOIN 'data/cost_rider_by_hour.csv' c    ON c.hour = hour(o.ordered_at)
JOIN 'data/experiment_assignment.csv' e ON e.customer_id = o.customer_id
LEFT JOIN refunds r                     ON r.order_id = o.order_id
WHERE o.status = 'DELIVERED';
