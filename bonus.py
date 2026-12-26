"""The three bonus parts. app.py shows them on the Bonus page."""
import pandas as pd


# ---------- 1. Do night users order more during the day too? ----------

def day_orders(orders):
    """Average day orders per customer, in the 8 weeks before and after night delivery began."""
    customers = pd.read_csv("data/customers.csv", index_col="customer_id")
    customers = customers[customers["signup_date"] < "2026-08-03"]        # here for all 16 weeks

    before = orders[~orders["since_launch"]]                              # ~ means "not"
    after = orders[orders["since_launch"] & ~orders["is_night"]]
    night = orders[orders["is_night"]]
    customers["day_orders_before"] = before["customer_id"].value_counts()
    customers["day_orders_after"] = after["customer_id"].value_counts()
    customers["ordered_at_night"] = customers.index.isin(night["customer_id"])
    customers = customers.fillna(0)                                       # no orders = 0
    return customers.groupby("ordered_at_night")[["day_orders_before", "day_orders_after"]].mean()


# ---------- 2. Night orders in the next 4 weeks ----------

def forecast(orders):
    """The rule: every night will be like the average night of the last week."""
    nights = orders[orders["is_night"]].groupby("order_date").size()      # orders on each of the 56 nights
    past = pd.DataFrame({"date": nights.index, "orders": nights.values, "type": "actual"})
    future = pd.DataFrame({"date": pd.date_range("2026-11-23", periods=28)})
    future["orders"] = nights.tail(7).mean()
    future["type"] = "forecast"
    return pd.concat([past, future])


def check_forecast(orders):
    """Hide the last 4 weeks, predict them from the first 4, and see how far off each rule is."""
    nights = orders[orders["is_night"]].groupby("order_date").size()
    known = nights.head(28)
    hidden = nights.tail(28)
    rows = []
    for weeks in [4, 2, 1]:
        guess = known.tail(7 * weeks).mean()
        miss = (guess - hidden).abs() / hidden
        rows.append([weeks, round(100 * miss.mean(), 1)])
    return pd.DataFrame(rows, columns=["Weeks averaged", "Average miss per night (%)"])


# ---------- 3. Ask the data ----------
# This is not an AI model. It looks for words it knows and puts together a SQL query.

# Other words for the same thing. "Late-night orders" are night orders. They are not late.
SAME = {"late night": "night", "latest": "last", "cities": "city", "bangalore": "bengaluru", "gurgaon": "gurugram",
        "user": "customer", "aov": "order value", "average gmv": "order value", "sales": "gmv",
        "profit": "margin", "loss": "margin", "money": "margin"}

# The search bar cannot answer questions with these words, and it says so.
TOO_HARD = ["per customer", "repeat", "share", "lift", "duplicate", "cancel", "16 weeks", "before", "forecast",
            "cost", "fee", "discount", "revenue", "rider"]

MEASURES = {"order": "count(*) AS orders",
            "customer": "count(DISTINCT customer_id) AS customers",
            "gmv": "round(sum(gmv), 2) AS gmv_in_rupees",
            "order value": "round(avg(gmv), 2) AS order_value_in_rupees",
            "margin": "round(avg(margin), 2) AS margin_in_rupees",
            "on time": "round(100 * avg(on_time::INT), 2) AS on_time_percent",
            "late": "round(100 * avg((NOT on_time)::INT), 2) AS late_percent",
            "refund": "round(100 * sum(refund_amount) / sum(gmv), 2) AS refund_percent",
            "net gmv": "round(sum(gmv - refund_amount), 2) AS net_gmv_in_rupees"}
GROUPS = {"city": "city", "store": "store_id", "hour": "order_hour", "week": "week_no",
          "group": "experiment_group", "free": "experiment_group", "control": "experiment_group"}
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]


def make_sql(question):
    """Turn a question into SQL. It returns an empty text if it cannot answer."""
    question = " " + question.lower()
    for sign in "-/?,.()":
        question = question.replace(sign, " ")
    for word in SAME:
        question = question.replace(word, SAME[word])
    for word in TOO_HARD:
        if word in question:
            return ""

    # What to calculate. If two words match, the later one in the list is used.
    # The space means "only at the start of a word", because "calculate" also has "late" in it.
    measure = ""
    for word in MEASURES:
        if " " + word in question:
            measure = MEASURES[word]

    # Which orders to use
    has_night = "night" in question                           # this also finds "midnight"
    has_day = " day" in question                              # the space keeps out "today" and "Monday"
    where = "since_launch"
    if has_night and not has_day:
        where += " AND is_night"
    if has_day and not has_night:
        where += " AND NOT is_night"
    cities = []
    for city in CITIES:
        if city.lower() in question:
            cities.append(f"city = '{city}'")
    if cities:
        where += " AND (" + " OR ".join(cities) + ")"

    # One row for each what?
    group = ""
    for word in GROUPS:
        if " " + word in question:
            group = GROUPS[word]
    if has_night and has_day:
        group = "period"
    if len(cities) > 1:
        group = "city"

    # "Hyderabad" does not say what to calculate. Then show the margin, by day and by night.
    if measure == "":
        if "how many" in question or (where == "since_launch" and group == ""):
            return ""
        measure = MEASURES["margin"]
        if group == "" and not has_night and not has_day:
            group = "period"

    # Put the pieces together
    if group == "":
        return f"""SELECT {measure}
FROM 'data/orders_clean.parquet'
WHERE {where}"""
    return f"""SELECT {group}, {measure}
FROM 'data/orders_clean.parquet'
WHERE {where}
GROUP BY {group}
ORDER BY {group}"""
