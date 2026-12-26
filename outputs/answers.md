# The answers, each with its query

Made by `python build.py`. Money is in rupees.

## Q1. Delivered orders after cleaning, all 16 weeks

|   delivered_orders |
|-------------------:|
|             316981 |

```sql
-- Q1. Delivered orders after cleaning, all 16 weeks
SELECT count(*) AS delivered_orders
FROM orders
```

## Q2. Net GMV (GMV minus refunds) by city since launch, ranked

| city      |       net_gmv |
|:----------|--------------:|
| Bengaluru | 32,123,771.74 |
| Mumbai    | 29,164,027.49 |
| Gurugram  | 17,017,372.66 |
| Hyderabad | 16,815,852.52 |

```sql
-- Q2. Net GMV (GMV minus refunds) by city since launch, ranked
SELECT city, round(sum(gmv - refund_amount), 2) AS net_gmv
FROM orders
WHERE since_launch
GROUP BY city
ORDER BY net_gmv DESC
```

## Q3. Share of orders since launch that are night orders

|   night_share_pct |
|------------------:|
|             16.89 |

```sql
-- Q3. Share of orders since launch that are night orders
SELECT round(100 * avg(is_night::INT), 2) AS night_share_pct
FROM orders
WHERE since_launch
```

## Q4. Average order value (GMV) of night and day orders since launch

| is_night   |   average_order_value |
|:-----------|----------------------:|
| True       |                475.08 |
| False      |                575.3  |

```sql
-- Q4. Average order value (GMV) of night and day orders since launch
SELECT is_night, round(avg(gmv), 2) AS average_order_value
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC
```

## Q5. On-time % (delivered within the promised minutes) since launch

| is_night   |   on_time_pct |
|:-----------|--------------:|
| True       |         80.31 |
| False      |         66.58 |

```sql
-- Q5. On-time % (delivered within the promised minutes) since launch
SELECT is_night, round(100 * avg(on_time::INT), 2) AS on_time_pct
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC
```

## Q6. Contribution margin per order since launch

| is_night   |   margin_per_order |
|:-----------|-------------------:|
| True       |             -21.52 |
| False      |              97.17 |

```sql
-- Q6. Contribution margin per order since launch
-- 16 night stores x 56 nights x Rs 2,300 charges every store-night, even one with no orders.
SELECT is_night,
       round((sum(margin_before_store) - CASE WHEN is_night THEN 16 * 56 * 2300 ELSE 0 END)
             / count(*), 2) AS margin_per_order
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC
```

## Q7. City with the most negative margin per night order (the first row)

| city      |   margin_per_night_order |
|:----------|-------------------------:|
| Hyderabad |                   -52.14 |
| Gurugram  |                   -50.65 |
| Mumbai    |                    -9.41 |
| Bengaluru |                    -1.77 |

```sql
-- Q7. City with the most negative margin per night order (the first row)
SELECT city, round(avg(margin), 2) AS margin_per_night_order
FROM orders
WHERE is_night
GROUP BY city
ORDER BY margin_per_night_order
```

## Q8. Night repeat rate: % of night customers with 2 or more night orders

|   repeat_rate_pct |
|------------------:|
|             85.72 |

```sql
-- Q8. Night repeat rate: % of night customers with 2 or more night orders
WITH customers AS (
    SELECT customer_id, count(*) AS night_orders
    FROM orders
    WHERE is_night
    GROUP BY customer_id
)
SELECT round(100 * avg((night_orders >= 2)::INT), 2) AS repeat_rate_pct
FROM customers
```

## Q9. Refund rate (refunded GMV as % of GMV) since launch

| is_night   |   refund_rate_pct |
|:-----------|------------------:|
| True       |              2.72 |
| False      |              1.81 |

```sql
-- Q9. Refund rate (refunded GMV as % of GMV) since launch
SELECT is_night, round(100 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC
```

## Q10. Duplicate order rows removed

|   duplicate_rows |
|-----------------:|
|             3702 |

```sql
-- Q10. Duplicate order rows removed
SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows
FROM raw
```

## Q11. Raw rows with a UTC time

|   utc_rows |
|-----------:|
|     102224 |

```sql
-- Q11. Raw rows with a UTC time
SELECT count(*) AS utc_rows
FROM raw
WHERE created_at LIKE '%Z'
```

## Q12. Night orders per assigned user in each experiment group, and the % lift

|   free_delivery |   control |   lift_pct |
|----------------:|----------:|-----------:|
|          0.7467 |    0.6501 |      14.85 |

```sql
-- Q12. Night orders per assigned user in each experiment group, and the % lift
-- LEFT JOIN keeps the users who never ordered at night. They count as 0.
WITH users AS (
    SELECT e.customer_id, e.experiment_group = 'free_delivery' AS is_free, count(o.order_id) AS night_orders
    FROM 'data/experiment_assignment.csv' e
    LEFT JOIN orders o ON o.customer_id = e.customer_id AND o.is_night
    GROUP BY ALL
)
SELECT round(avg(night_orders) FILTER (WHERE is_free), 4)     AS free_delivery,
       round(avg(night_orders) FILTER (WHERE NOT is_free), 4) AS control,
       round(100 * (avg(night_orders) FILTER (WHERE is_free)
                    / avg(night_orders) FILTER (WHERE NOT is_free) - 1), 2) AS lift_pct
FROM users
```

## Data quality 1. How many raw rows does each problem touch?

|   duplicate_rows |   utc_times |   wrong_city_names |   test_orders |   refund_rows |   cancelled_orders |
|-----------------:|------------:|-------------------:|--------------:|--------------:|-------------------:|
|             3702 |      102224 |             102359 |           917 |         10128 |               8793 |

```sql
-- Data quality 1. How many raw rows does each problem touch?
SELECT count(*) - count(DISTINCT order_id)            AS duplicate_rows,
       count(*) FILTER (WHERE created_at LIKE '%Z')   AS utc_times,
       count(*) FILTER (WHERE city NOT IN ('Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad')) AS wrong_city_names,
       count(*) FILTER (WHERE is_test)                AS test_orders,
       count(*) FILTER (WHERE status = 'REFUNDED')    AS refund_rows,
       count(*) FILTER (WHERE status = 'CANCELLED')   AS cancelled_orders
FROM raw
```

## Data quality 2. How many rows are left after each step?

|   raw_rows |   without_duplicates |   without_test_orders |   without_cancelled |   without_refund_rows |
|-----------:|---------------------:|----------------------:|--------------------:|----------------------:|
|     340249 |               336547 |                335647 |              326986 |                316981 |

```sql
-- Data quality 2. How many rows are left after each step?
SELECT count(*)                                                 AS raw_rows,
       count(DISTINCT order_id)                                 AS without_duplicates,
       (SELECT count(*) FROM clean)                             AS without_test_orders,
       (SELECT count(*) FROM clean WHERE status <> 'CANCELLED') AS without_cancelled,
       (SELECT count(*) FROM orders)                            AS without_refund_rows
FROM raw
```

## Data quality 3. How many night orders would we count without the time fix?

|   night_orders_without_fix |   night_orders_with_fix |
|---------------------------:|------------------------:|
|                      23928 |                   29343 |

```sql
-- Data quality 3. How many night orders would we count without the time fix?
SELECT count(DISTINCT order_id)                      AS night_orders_without_fix,
       (SELECT count(*) FROM orders WHERE is_night)  AS night_orders_with_fix
FROM raw
WHERE status = 'DELIVERED' AND NOT is_test
  AND substr(created_at, 1, 10) >= '2026-09-28'    -- the date
  AND substr(created_at, 12, 2) < '04'             -- the hour
```

## Margin 1. From GMV to margin, for the average order since launch

| is_night   |    gmv |   discount |   goods_margin |   delivery_fee |   rider_cost |   packaging_cost |   store_cost |   margin |
|:-----------|-------:|-----------:|---------------:|---------------:|-------------:|-----------------:|-------------:|---------:|
| True       | 475.08 |      10.84 |         102.13 |          11.58 |        58    |                7 |        70.23 |   -21.52 |
| False      | 575.3  |      11.73 |         123.99 |          15    |        34.81 |                7 |         0    |    97.17 |

```sql
-- Margin 1. From GMV to margin, for the average order since launch
SELECT is_night,
       round(avg(gmv), 2)            AS gmv,
       round(avg(discount), 2)       AS discount,
       round(avg(goods_margin), 2)   AS goods_margin,
       round(avg(delivery_fee), 2)   AS delivery_fee,
       round(avg(rider_cost), 2)     AS rider_cost,
       round(avg(packaging_cost), 2) AS packaging_cost,
       round(avg(store_cost), 2)     AS store_cost,
       round(avg(margin), 2)         AS margin
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC
```

## Margin 2. Margin per order by city and hour band, since launch

| city      |   00-04 Night |   04-12 Morning |   12-17 Afternoon |   17-22 Evening |   22-24 Late evening |
|:----------|--------------:|----------------:|------------------:|----------------:|---------------------:|
| Bengaluru |         -1.77 |           97.7  |             99.5  |           96.97 |                88.85 |
| Gurugram  |        -50.65 |           98.12 |             99.33 |           98.04 |                90.26 |
| Hyderabad |        -52.14 |           96.94 |             98.11 |           97.99 |                91.37 |
| Mumbai    |         -9.41 |           97.62 |             98.39 |           97.74 |                90.41 |

```sql
-- Margin 2. Margin per order by city and hour band, since launch
PIVOT (SELECT city, hour_band, margin FROM orders WHERE since_launch)
ON hour_band
USING round(avg(margin), 2)
GROUP BY city
ORDER BY city
```

## Experiment check. Did each group pay the right fee for its night orders?

| experiment_group   |   night_orders |   lowest_fee |   highest_fee |
|:-------------------|---------------:|-------------:|--------------:|
| control            |          13589 |           25 |            25 |
| free_delivery      |          15754 |            0 |             0 |

```sql
-- Experiment check. Did each group pay the right fee for its night orders?
SELECT experiment_group, count(*) AS night_orders, min(delivery_fee) AS lowest_fee, max(delivery_fee) AS highest_fee
FROM orders
WHERE is_night
GROUP BY experiment_group
ORDER BY experiment_group
```
