"""The Zippto Night Owl dashboard.   Run it with:  streamlit run app.py

This file has four parts:
  1. Load the data
  2. Small helpers: a title, a dark banner, a white card
  3. One function for each page
  4. The menu
The charts are in charts.py. The colours are in assets/style.css.
Every number in a card or a chart is worked out from the data. The sentences are typed.
"""
import os
from datetime import date, timedelta
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

import bonus
import charts

os.chdir(Path(__file__).parent)        # work in the folder of this file, so that "data/..." is always found

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide",
                   initial_sidebar_state=260)               # the side menu is 260 pixels wide
st.logo("assets/logo.svg", size="large")
st.html(Path("assets/style.css"))


# ==================== 1. LOAD THE DATA ====================

@st.cache_resource                      # read the file once, and let all visitors share the same tables
def load_orders():
    orders = pd.read_parquet("data/orders_clean.parquet")
    night = orders[orders["period"] == "Night"]
    day = orders[(orders["period"] == "Day") & orders["since_launch"]]
    return orders, night, day


orders, night, day = load_orders()

# Cut the report at every "## " heading.  report["CFO memo"] is then the text of the memo.
report_text = Path("report/REPORT.md").read_text(encoding="utf-8")
report = {}
for part in report_text.split("\n## "):
    heading, text = part.split("\n", 1)
    report[heading] = text
report["Every query"] = Path("outputs/answers.md").read_text(encoding="utf-8")


# ==================== 2. SMALL HELPERS ====================

def show_title(section, title, note):
    """The top of a page."""
    st.markdown(f":blue[**{section}**]\n# {title}\n{note}")


def show_banner(message, note):
    """The dark box. It returns three empty places, one for each number."""
    box = st.container(key="banner")
    text, a, b, c = box.columns([5, 2, 2, 2], vertical_alignment="center")
    text.subheader(message)
    text.write(note)
    return a, b, c


def card(place, title, note):
    """A white box with a title. A chart or a table goes inside it."""
    box = place.container(key="card_" + title, border=True, height="stretch")
    box.subheader(title)
    box.caption(note)
    return box


def show_report(heading):
    """One part of the report, on a white card."""
    box = st.container(key="card_" + heading, border=True)
    box.markdown(report[heading])


def number_card(place, icon, name, value, by_week, colour):
    """One big number. The small chart shows the same number week by week."""
    change = None
    if len(by_week) > 1:
        change = round(by_week.iloc[-1] - by_week.iloc[-2], 2)      # the last week minus the week before
    place.metric(f":{colour}[:material/{icon}:] {name}", value, change, delta_color=colour,
                 delta_description="in a week", chart_data=by_week, chart_type="area", border=True)


def city_card(place, city, rupees, note):
    """One city. A loss is red and a profit is green."""
    colour = "red" if rupees < 0 else "green"
    box = place.container(key="city_" + city, border=True, height="stretch")
    box.write(city)
    box.subheader(f":{colour}[Rs {rupees:,}]")
    box.caption(note)


def repeat_rate(data):
    """% of customers with 2 or more orders."""
    orders_per_customer = data["customer_id"].value_counts()
    return 100 * (orders_per_customer >= 2).mean()


def night_or_day(place, data):
    """Two buttons, Night and Day. It returns only the orders of the chosen one."""
    choices = sorted(data["period"].unique(), reverse=True)         # Night comes first
    chosen = place.segmented_control("Period", choices, default=choices[0], required=True,
                                     label_visibility="collapsed")
    return data[data["period"] == chosen]


# ---------- The search bar ----------

def write_question(example):
    """Runs when an example is clicked. It writes the example in the search box."""
    st.session_state["question"] = example


def search_bar():
    """The box where you type a question, with three examples under it."""
    question = st.text_input("Search", key="question", placeholder="Ask the data: margin at night by city",
                             icon=":material/search:", label_visibility="collapsed")
    row = st.container(horizontal=True, gap="xsmall")
    for example in ["night margin by city", "late orders by hour", "refund rate"]:
        row.button(example, on_click=write_question, args=[example])
    return question


def show_answer(question):
    """Turn the question into SQL, run it, and show the answer beside the query."""
    sql = bonus.make_sql(question)
    if sql == "":
        st.info("I can't answer that one. Please use a word like orders, margin, GMV, late or refund. "
                "The 12 answers page has the answers to the 12 questions.")
        return
    answer = duckdb.connect().sql(sql).df()             # a new connection, so two people can search at once
    box = card(st, "Answer: " + question, "Delivered orders since launch. The filters do not change this answer.")
    left, right = box.columns([3, 2])
    if len(answer) == 1:
        name = answer.columns[-1]                       # the last column holds the number
        left.metric(name.replace("_", " "), f"{answer[name][0]:,}")
    else:
        left.plotly_chart(charts.answer_bars(answer))
    right.code(sql, language="sql")


# ---------- The filters ----------

def choose_orders():
    """Show the four filters in the side menu. It returns only the orders that match them."""
    side = st.sidebar
    side.header("Filters")
    cities = side.multiselect("City", sorted(orders["city"].unique()), placeholder="All cities")
    bands = side.multiselect("Hour band", sorted(orders["hour_band"].unique()), placeholder="All hours")
    first, last = side.slider("Weeks starting", date(2026, 8, 3), date(2026, 11, 16),
                              value=(date(2026, 9, 28), date(2026, 11, 16)),
                              step=timedelta(days=7), format="DD MMM",
                              help="Night delivery began on 28 September")
    group = side.selectbox("Experiment group", ["All users", "free_delivery", "control"])

    data = orders[orders["week_start"].between(first, last)]
    if cities:                                                      # nothing chosen means "all"
        data = data[data["city"].isin(cities)]
    if bands:
        data = data[data["hour_band"].isin(bands)]
    if group != "All users":
        data = data[data["experiment_group"] == group]
    if data.empty:
        st.warning("No orders match these filters. Night delivery began on 28 September.")
        st.stop()
    return data


def show_chips(data):
    """The small labels under the title. They describe the orders that were chosen."""
    first_day = data["order_date"].min()
    last_day = data["order_date"].max()
    cities = data["city"].nunique()                                 # nunique: how many different ones
    stores = data["store_id"].nunique()
    customers = data["customer_id"].nunique()
    st.markdown(f":blue-badge[{first_day:%d %b} to {last_day:%d %b %Y}] :blue-badge[Cities: {cities}] "
                f":blue-badge[Stores: {stores}] :blue-badge[Customers: {customers:,}]")


# ==================== 3. THE PAGES ====================

def overview_page():
    """The main page: the answer, six numbers and five charts."""
    data = chosen_orders                                    # the orders that match the filters, from part 4

    # The title is on the left, the search bar is on the right
    left, right = st.columns([3, 2], vertical_alignment="bottom")
    with left:
        show_title("PERFORMANCE", "Night delivery overview", "Are midnight to 4 AM orders making or losing money?")
        show_chips(data)
    with right:
        question = search_bar()
    if question:
        show_answer(question)

    # The answer in one line
    night_margin = night["margin"].mean()
    day_margin = day["margin"].mean()
    night_loss = 0 - night["margin"].sum() / 100_000                # 1 lakh = 100,000
    a, b, c = show_banner("Nights lose money because each store gets too few orders.",
                          "Since launch, all cities. These three numbers do not change with the filters.")
    a.metric("margin per night order", f":red[Rs {night_margin:.2f}]")
    b.metric("margin per day order", f":green[Rs {day_margin:.2f}]")
    c.metric("lost on nights in 8 weeks", f":yellow[Rs {night_loss:.1f} lakh]")

    # Six number cards
    gmv = data["gmv"].sum() / 10_000_000                            # 1 crore = 10,000,000
    order_value = data["gmv"].mean()
    margin = data["margin"].mean()
    on_time = 100 * data["on_time"].mean()
    weeks = data.groupby("week_start")                              # the same orders, one group for each week
    a, b, c, d, e, f = st.columns(6)
    number_card(a, "shopping_bag", "Orders", f"{len(data):,}", weeks.size(), "blue")
    number_card(b, "payments", "GMV (Rs crore)", f"{gmv:.2f}", weeks["gmv"].sum() / 10_000_000, "violet")
    number_card(c, "receipt_long", "Order value (AOV)", f"Rs {order_value:.2f}", weeks["gmv"].mean(), "orange")
    number_card(d, "savings", "Margin per order", f"Rs {margin:.2f}", weeks["margin"].mean(), "green")
    number_card(e, "sync", "Repeat rate", f"{repeat_rate(data):.1f}%", weeks.apply(repeat_rate), "blue")
    number_card(f, "timer", "On time", f"{on_time:.1f}%", 100 * weeks["on_time"].mean(), "violet")

    # Two charts side by side
    left, right = st.columns([3, 2])
    box = card(left, "Where the money goes on an average order", "Income first, then each cost, then what is left")
    box.plotly_chart(charts.margin_steps(night_or_day(box, data)))
    box = card(right, "Night orders per store, against break-even",
               "Red line: the orders that pay for the Rs 2,300 nightly store cost. All night orders since launch.")
    box.plotly_chart(charts.break_even(night))

    # Two more charts side by side
    left, right = st.columns([3, 2])
    box = card(left, "Week by week, night against day", "Choose what to compare")
    measure = box.segmented_control("Measure", ["Orders", "GMV (Rs lakh)", "Margin (Rs per order)", "On time (%)"],
                                    default="Orders", required=True, label_visibility="collapsed")
    box.plotly_chart(charts.weekly(data, measure))
    box = card(right, "Where the GMV comes from", "Share of each city")
    box.plotly_chart(charts.city_share(data))

    # One wide chart
    box = card(st, "Margin per order by city and time of day", "In rupees. Green makes money, red loses money.")
    box.plotly_chart(charts.margin_grid(data))


def stores_page():
    """Go deeper: all cities, one city, one store."""
    data = chosen_orders                                    # the orders that match the filters, from part 4
    show_title("PERFORMANCE", "Cities and stores", "Go from a city to one store to one hour.")
    show_chips(data)
    data = night_or_day(st, data)

    # One card for each city. The city with the most orders comes first.
    cities = data["city"].value_counts().index
    for place, city in zip(st.columns(4), cities):
        in_city = data[data["city"] == city]
        margin = round(in_city["margin"].mean(), 2)
        city_card(place, city, margin, f"margin per order, {len(in_city):,} orders")

    left, right = st.columns(2)
    box = card(left, "All stores at a glance", "A bigger box has more orders. Green makes money, red loses money.")
    box.plotly_chart(charts.store_map(data))
    box = card(right, "Orders and margin of each store", "One dot for each store. Below the red line it loses money.")
    box.plotly_chart(charts.store_dots(data))

    # Go deeper: choose a city, then a store, and see its hours
    left, right = st.columns(2)
    box = card(left, "1. Choose a city", "Its stores, with money in rupees")
    city = box.selectbox("City", cities, label_visibility="collapsed")
    in_city = data[data["city"] == city]
    stores = in_city.groupby("store_id").agg(
        {"order_id": "count", "gmv": "mean", "margin": "mean", "on_time": "mean"})
    stores.columns = ["Orders", "Order value", "Margin", "On time"]
    stores.index.name = "Store"
    box.dataframe(stores.round(2), column_config={"On time": st.column_config.ProgressColumn(format="percent")})

    box = card(right, "2. Choose a store", "Margin per order in each hour. Red bars lose money.")
    store = box.selectbox("Store", stores.index, label_visibility="collapsed")
    box.plotly_chart(charts.margin_by_hour(in_city[in_city["store_id"] == store]))


def economics_page():
    """The margin of an average night order and an average day order."""
    show_title("ANALYSIS", "Unit economics", "How much money is left from one order, after every cost?")
    left, right = st.columns(2)
    box = card(left, "An average night order", "The night store cost turns a small profit into a loss")
    box.plotly_chart(charts.margin_steps(night))
    box = card(right, "An average day order", "Day orders do not pay for a night store")
    box.plotly_chart(charts.margin_steps(day))
    show_report("2. Unit economics")


def experiment_page():
    """Did free delivery work? The numbers were worked out by experiment.py."""
    show_title("ANALYSIS", "Free delivery experiment",
               "Half of the 42,000 users got free night delivery and half paid Rs 25. Did it work?")
    results = pd.read_csv("outputs/experiment.csv", index_col="measure")
    weeks = pd.read_csv("outputs/weekly_lift.csv")
    lift = 100 * (weeks["free_delivery"].sum() / weeks["control"].sum() - 1)    # all 8 weeks together
    last_lift = round(weeks["lift"].iloc[-1])                                   # only the last week
    margin = results.loc["Night margin per user (Rs, before store cost)", "difference"]

    a, b, c = show_banner("It worked at first, then stopped, and it cost more than it earned.",
                          "The free delivery group against the control group, 28 September to 22 November.")
    a.metric("night orders per user", f":green[{lift:+.2f}%]")
    b.metric("extra orders in week 8", f":yellow[{last_lift}%]")
    c.metric("margin per user", f":red[Rs {margin:.2f}]")

    box = card(st, "The effect faded to zero in 8 weeks", "Extra night orders per user in the free delivery group")
    box.plotly_chart(charts.weekly_lift(weeks))
    show_report("4. Experiment")


def memo_page():
    """What to do in each city, and the memo to the CFO."""
    show_title("ANALYSIS", "CFO decision", "Expected profit per store per night, if every user pays the Rs 25 fee")
    profit = pd.read_csv("outputs/everyone_pays.csv", index_col="city")["profit"].round().astype(int)
    a, b, c, d = st.columns(4)
    city_card(a, "Bengaluru", profit["Bengaluru"], "**Keep** nights for 4 more weeks")
    city_card(b, "Mumbai", profit["Mumbai"], "**Keep** nights for 4 more weeks")
    city_card(c, "Gurugram", profit["Gurugram"], "**Pause** nights")
    city_card(d, "Hyderabad", profit["Hyderabad"], "**Pause** nights")
    show_report("CFO memo")


def bonus_page():
    """The three bonus parts. The work is done in bonus.py."""
    show_title("ANALYSIS", "Bonus", "Day orders of night users, a 4-week forecast, and a search bar for the data.")
    left, right = st.columns([2, 3])
    box = card(left, "1. Do night users order more by day too? No.",
               "Day orders per customer, in the 8 weeks before and after night delivery began")
    box.plotly_chart(charts.before_after(bonus.day_orders(orders)))
    box = card(right, "2. The next 4 weeks: about 505 night orders a night, 14,152 in total",
               "If nothing changes. Every night is expected to be like the average night of the last week.")
    box.plotly_chart(charts.forecast_line(bonus.forecast(orders)))

    box = card(st, "How the forecast rule was chosen",
               "Weeks 5 to 8 were hidden and predicted in three ways. Averaging only 1 week had the smallest miss.")
    box.dataframe(bonus.check_forecast(orders), hide_index=True)

    with card(st, "3. Ask the data", "Type a question or click an example. The search bar looks for words it knows, "
              "such as margin, night or city, and builds a SQL query. It is not an AI model."):
        question = search_bar()
    if question:
        show_answer(question)


def answers_page():
    """The 12 answers, and every query with its result."""
    show_title("EVIDENCE", "Answers to the 12 questions", "Short answers first, then every query with its result.")
    show_report("3. The 12 questions")
    show_report("Every query")


def quality_page():
    """The problems in the raw file and how each one was fixed."""
    show_title("EVIDENCE", "Data quality", "What was wrong in the raw file, and how it was fixed.")
    a, b, c = show_banner("Six problems were found and fixed.",
                          "Five fixes are in sql/1_clean.sql. Cancelled orders are left out in sql/2_margin.sql.")
    raw_rows = 340_249                                  # typed here, because the raw file is too big for GitHub
    a.metric("rows in the raw file", f":yellow[{raw_rows:,}]")
    b.metric("rows removed or moved", f":red[{raw_rows - len(orders):,}]")
    c.metric("clean delivered orders", f":green[{len(orders):,}]")
    show_report("1. Data quality")


def ai_page():
    """Part 6 of the report."""
    show_title("EVIDENCE", "How AI was used", "Where AI helped, how it was checked, and one place it was wrong.")
    show_report("6. How AI was used")


# ==================== 4. THE MENU ====================

page = st.navigation({
    "Performance": [st.Page(overview_page, title="Overview", icon=":material/space_dashboard:"),
                    st.Page(stores_page, title="Cities and stores", icon=":material/storefront:")],
    "Analysis": [st.Page(economics_page, title="Unit economics", icon=":material/payments:"),
                 st.Page(experiment_page, title="Experiment", icon=":material/science:"),
                 st.Page(memo_page, title="CFO decision", icon=":material/gavel:"),
                 st.Page(bonus_page, title="Bonus", icon=":material/star:")],
    "Evidence": [st.Page(answers_page, title="12 answers", icon=":material/checklist:"),
                 st.Page(quality_page, title="Data quality", icon=":material/verified:"),
                 st.Page(ai_page, title="AI use", icon=":material/smart_toy:")],
})
# The first two pages share the same filters. They stay the same when you go from one page to the other.
if page.title in ["Overview", "Cities and stores"]:
    chosen_orders = choose_orders()
page.run()
