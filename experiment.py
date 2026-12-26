"""The experiment: did free delivery work, and did the effect last?

Run it after build.py:  python experiment.py
"""
import duckdb
import pandas as pd
from scipy import stats

# ---------- 1. One row for each user in the experiment ----------
# LEFT JOIN keeps the users who never ordered. They count as 0, so the two groups stay comparable.

users = duckdb.sql("""
    SELECT e.customer_id, e.experiment_group, c.city,
           date_diff('day', c.signup_date, DATE '2026-09-28')         AS days_since_signup,
           count(*) FILTER (WHERE NOT o.since_launch)                 AS orders_before,
           count(*) FILTER (WHERE o.since_launch AND NOT o.is_night)  AS day_orders,
           count(*) FILTER (WHERE o.is_night)                         AS night_orders,
           count(*) FILTER (WHERE o.is_night AND o.week_no <= 10)     AS weeks_1_and_2,
           count(*) FILTER (WHERE o.is_night AND o.week_no >= 15)     AS weeks_7_and_8,
           avg(o.gmv) FILTER (WHERE o.is_night)                       AS order_value,
           coalesce(sum(o.margin_before_store) FILTER (WHERE o.is_night), 0) AS night_margin
    FROM 'data/experiment_assignment.csv' e
    JOIN 'data/customers.csv' c USING (customer_id)
    LEFT JOIN 'data/orders_clean.parquet' o USING (customer_id)
    GROUP BY ALL
""").df()
users["converted"] = 100 * (users["night_orders"] > 0)         # 100 if the user ordered at night, 0 if not
users["change"] = users["weeks_7_and_8"] - users["weeks_1_and_2"]

free = users[users["experiment_group"] == "free_delivery"]
control = users[users["experiment_group"] == "control"]


# ---------- 2. Compare the two groups ----------

def compare(measure, column):
    """Compare the average of one column in the two groups, with a t-test."""
    a = free[column].dropna()
    b = control[column].dropna()
    test = stats.ttest_ind(a, b, equal_var=False)
    low, high = test.confidence_interval()                   # the 95% range of the difference
    return [measure, a.mean(), b.mean(), a.mean() - b.mean(), low, high, test.pvalue]


results = pd.DataFrame([
    # Were the groups alike before the test?
    compare("Before launch: orders per user", "orders_before"),
    compare("Before launch: days since signup", "days_since_signup"),
    # What did free delivery change?
    compare("Conversion: % of users with a night order", "converted"),
    compare("Frequency: night orders per user", "night_orders"),
    compare("Average night order value (Rs)", "order_value"),
    compare("Night margin per user (Rs, before store cost)", "night_margin"),
    compare("Day orders per user", "day_orders"),
    # Did the effect last?
    compare("Night orders per user in weeks 1 and 2", "weeks_1_and_2"),
    compare("Night orders per user in weeks 7 and 8", "weeks_7_and_8"),
    compare("Change from weeks 1-2 to weeks 7-8", "change"),
], columns=["measure", "free_delivery", "control", "difference", "low", "high", "p_value"])

results.round(3).to_csv("outputs/experiment.csv", index=False)
print(results.round(3).to_string(index=False))

# The random split should also give equal group sizes and the same mix of cities. Large p-values are good.
cities = pd.crosstab(users["city"], users["experiment_group"])
print("\nGroup sizes:", len(free), "and", len(control))
print("p-value for the sizes: ", round(stats.chisquare([len(free), len(control)]).pvalue, 2))
print("p-value for the cities:", round(stats.chi2_contingency(cities).pvalue, 2))


# ---------- 3. The lift in each week ----------
# Lift: how many more night orders per user the free group placed, in %.

weeks = duckdb.sql("""
    SELECT week_no - 8 AS week,                            -- night delivery began in week 9
           count(*) FILTER (WHERE experiment_group = 'free_delivery') AS free_delivery,
           count(*) FILTER (WHERE experiment_group = 'control')       AS control
    FROM 'data/orders_clean.parquet'
    WHERE is_night
    GROUP BY week
    ORDER BY week
""").df()
weeks["free_delivery"] = weeks["free_delivery"] / len(free)                # orders per user, not just orders
weeks["control"] = weeks["control"] / len(control)
weeks["lift"] = 100 * (weeks["free_delivery"] / weeks["control"] - 1)
weeks.to_csv("outputs/weekly_lift.csv", index=False)
print()
print(weeks.round(3).to_string(index=False))


# ---------- 4. What if every user paid the Rs 25 fee? ----------
# The control group shows how people order when they pay. Apply that to all users of each city.

margin_per_order = control["night_margin"].sum() / control["night_orders"].sum()
print("\nOrders a store needs each night to cover Rs 2,300:", round(2300 / margin_per_order, 1))

users_per_store = users.groupby("city").size() / (4 * 56)                 # 4 night stores, 56 nights
paying = control.groupby("city")["night_margin"].agg(["mean", "sem"])     # sem: how far off the mean could be
plan = pd.DataFrame({
    "orders": control.groupby("city")["night_orders"].mean() * users_per_store,
    "profit": paying["mean"] * users_per_store - 2300,
    "low": (paying["mean"] - 1.96 * paying["sem"]) * users_per_store - 2300,
    "high": (paying["mean"] + 1.96 * paying["sem"]) * users_per_store - 2300,
})
plan.round(1).to_csv("outputs/everyone_pays.csv")
print("\nFor each store and night, if everyone pays:")
print(plan.round(1))
