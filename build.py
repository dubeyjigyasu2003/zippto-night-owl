"""Run the three SQL files, save the results, and check them a second way.

Run it with:  python build.py        (it needs data/orders.csv, see README.md)
"""
from pathlib import Path

import duckdb
import pandas as pd

# ---------- 1. Clean the data and work out the margin ----------

duckdb.execute(Path("sql/1_clean.sql").read_text())
duckdb.execute(Path("sql/2_margin.sql").read_text())
duckdb.execute("COPY orders TO 'data/orders_clean.parquet' (COMPRESSION zstd)")


# ---------- 2. Answer the questions ----------

page = "# The answers, each with its query\n\nMade by `python build.py`. Money is in rupees.\n"
queries = Path("sql/3_questions.sql").read_text().split(";")[:-1]    # every query ends with a ;
for query in queries:
    title = query.strip().split("\n")[0].replace("-- ", "")          # the first line is the title
    answer = duckdb.sql(query).df()
    table = answer.to_markdown(index=False, floatfmt=",.10g")
    page += f"\n## {title}\n\n{table}\n\n```sql\n{query.strip()}\n```\n"
Path("outputs/answers.md").write_text(page)


# ---------- 3. Check the results ----------

orders = duckdb.sql("SELECT * FROM orders").df()
night = orders[orders["is_night"]]
store_city = pd.read_csv("data/stores.csv").set_index("store_id")["city"]

# The program stops here if one of these is not true.
assert orders["order_id"].is_unique                                     # no duplicates are left
assert night["since_launch"].all()                                      # no night orders before 28 September
assert (orders["city"] == orders["store_id"].map(store_city)).all()     # the city matches the store's city
assert round(night["store_cost"].sum()) == 16 * 56 * 2300               # the full store cost is charged

# Now clean the raw file again in pandas, without the SQL, and compare.
raw = pd.read_csv("data/orders.csv")
is_utc = raw["created_at"].str.endswith("Z")
raw["time"] = pd.to_datetime(raw["created_at"].str.replace("T", " ").str.replace("Z", ""))
raw.loc[is_utc, "time"] += pd.Timedelta(hours=5, minutes=30)
again = raw[(raw["status"] == "DELIVERED") & ~raw["is_test"]].drop_duplicates("order_id")
again = again[again["time"].dt.hour < 4]
margin = 0.22 * (again["gmv"] - again["discount"]) + again["delivery_fee"] - 58 - 7
margin_per_order = (margin.sum() - 16 * 56 * 2300) / len(again)
on_time = again["delivered_minutes"] <= again["promised_minutes"]

print("At night                SQL     pandas")
print("Orders            ", len(night), "   ", len(again))
print("Order value       ", round(night["gmv"].mean(), 2), "  ", round(again["gmv"].mean(), 2))
print("Margin per order  ", round(night["margin"].mean(), 2), "  ", round(margin_per_order, 2))
print("On-time %         ", round(100 * night["on_time"].mean(), 2), "   ", round(100 * on_time.mean(), 2))
print("All checks passed. See outputs/answers.md for the answers.")
