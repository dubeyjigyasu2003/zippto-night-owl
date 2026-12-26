"""The charts of the dashboard. Every function takes a table and gives back one chart.

Most of them have three steps:  make a small table,  draw it,  tidy it.
"""
import plotly.express as px
import plotly.graph_objects as go

BLUE = "#3057e1"
GOLD = "#d98a0b"
GREEN = "#0e9f83"
PURPLE = "#b0389a"
RED = "#d8404a"
GREY = "#9fb0d8"
CITY_COLOURS = {"Bengaluru": BLUE, "Mumbai": GOLD, "Gurugram": GREEN, "Hyderabad": PURPLE}
RED_TO_GREEN = [RED, "#f6c9c8", "white", "#b4e3d8", GREEN]


def tidy(fig, height):
    """Set the height, make the margins small, and put the legend on top."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=0), bargap=0.4,
                      legend=dict(orientation="h", y=1.05, yanchor="bottom", title=None))
    return fig


# ---------- Overview ----------

def margin_steps(orders):
    """The average order: first what it earns, then each cost, then what is left. (<br> starts a new line.)"""
    average = orders[["goods_margin", "delivery_fee", "rider_cost", "packaging_cost", "store_cost", "margin"]].mean()
    names = ["Goods<br>margin", "Delivery<br>fee", "Rider", "Packaging", "Night<br>store", "Margin"]
    steps = [average["goods_margin"], average["delivery_fee"],
             0 - average["rider_cost"], 0 - average["packaging_cost"], 0 - average["store_cost"],      # costs go down
             average["margin"]]
    kinds = ["relative", "relative", "relative", "relative", "relative", "total"]     # the last bar is the total

    fig = go.Figure(go.Waterfall(x=names, y=steps, measure=kinds, text=[f"{step:+.1f}" for step in steps]))
    fig.update_traces(textposition="outside", cliponaxis=False,
                      increasing_marker_color=GREEN, decreasing_marker_color=GOLD,
                      totals_marker_color=RED if average["margin"] < 0 else BLUE)
    fig.update_yaxes(title="Rs per order")
    return tidy(fig, 330)


def break_even(night):
    """Orders per store per night in each city. The red line is the number that pays for the store."""
    cities = night.groupby("city", as_index=False).agg({"order_id": "count", "margin_before_store": "mean"})
    cities["orders"] = cities["order_id"] / (4 * 56)                  # 4 night stores in each city, 56 nights
    cities["needed"] = 2300 / cities["margin_before_store"]           # a store costs Rs 2,300 a night
    cities = cities.sort_values("orders", ascending=False)

    fig = px.bar(cities, x="orders", y="city", color="city", color_discrete_map=CITY_COLOURS, text_auto=".0f",
                 labels={"orders": "Orders per store per night", "city": ""}, range_x=[0, 64])
    fig.add_scatter(x=cities["needed"], y=cities["city"], mode="markers+text", text=cities["needed"].round(),
                    textposition="middle right",
                    marker=dict(symbol="line-ns", size=30, line=dict(color=RED, width=3)))
    fig.update_layout(showlegend=False)
    return tidy(fig, 370)


def weekly(orders, measure):
    """Night and day in each week. `measure` is the button that was clicked."""
    weeks = orders.groupby(["week_start", "period"], as_index=False).agg(
        {"order_id": "count", "gmv": "sum", "margin": "mean", "on_time": "mean"})
    weeks.columns = ["week", "period", "Orders", "GMV (Rs lakh)", "Margin (Rs per order)", "On time (%)"]
    weeks["GMV (Rs lakh)"] = weeks["GMV (Rs lakh)"] / 100_000
    weeks["On time (%)"] = weeks["On time (%)"] * 100

    fig = px.line(weeks, x="week", y=measure, color="period", markers=True, labels={"week": ""},
                  color_discrete_map={"Night": BLUE, "Day": GOLD})
    fig.update_traces(line_width=3, marker_size=8)
    fig.update_xaxes(tickvals=weeks["week"], tickformat="%d %b")
    fig.update_yaxes(rangemode="tozero")
    return tidy(fig, 320)


def city_share(orders):
    """How much of the GMV comes from each city."""
    cities = orders.groupby("city", as_index=False)["gmv"].sum()
    total = cities["gmv"].sum() / 10_000_000

    fig = px.pie(cities, names="city", values="gmv", color="city", color_discrete_map=CITY_COLOURS, hole=0.62)
    fig.update_traces(textinfo="label+percent", textposition="outside", automargin=True,
                      marker_line=dict(color="white", width=4))
    fig.add_annotation(text=f"<b>{total:.2f}</b><br>Rs crore", showarrow=False, font_size=20)
    fig.update_layout(showlegend=False)
    return tidy(fig, 320)


def margin_grid(orders):
    """Margin per order for each city and hour band. Green makes money, red loses money."""
    grid = orders.pivot_table(index="city", columns="hour_band", values="margin")

    fig = px.imshow(grid, text_auto=".1f", aspect="auto", labels={"x": "", "y": "", "color": "Rs per order"},
                    range_color=[-75, 75], color_continuous_scale=RED_TO_GREEN)
    fig.update_traces(xgap=5, ygap=5)
    fig.update_xaxes(side="top")
    fig.update_layout(coloraxis_showscale=False)
    return tidy(fig, 290)


# ---------- Cities and stores ----------

def store_map(orders):
    """One box for each store. A bigger box has more orders, a redder box loses more money."""
    stores = orders.groupby(["city", "store_id"], as_index=False).agg({"order_id": "count", "margin": "mean"})
    stores["label"] = stores["store_id"] + "<br>Rs " + stores["margin"].round(1).astype(str)

    fig = px.treemap(stores, path=[px.Constant("All stores"), "city", "label"], values="order_id", color="margin",
                     labels={"order_id": "orders", "margin": "Rs per order"},
                     range_color=[-75, 75], color_continuous_scale=RED_TO_GREEN)
    fig.update_traces(marker_cornerradius=6)
    fig.update_layout(coloraxis_showscale=False)
    return tidy(fig, 370)


def store_dots(orders):
    """One dot for each store: how many orders it gets, and what one order earns."""
    stores = orders.groupby(["city", "store_id"], as_index=False).agg({"order_id": "count", "margin": "mean"})
    stores["orders"] = stores["order_id"] / orders["order_date"].nunique()

    fig = px.scatter(stores, x="orders", y="margin", color="city", color_discrete_map=CITY_COLOURS,
                     hover_name="store_id", labels={"orders": "Average orders per store", "margin": "Rs per order"})
    fig.update_traces(marker=dict(size=15, line=dict(color="white", width=2)))
    fig.add_hline(y=0, line=dict(color=RED, dash="dash"))
    return tidy(fig, 370)


def margin_by_hour(orders):
    """Margin per order in each hour. Red bars lose money."""
    hours = orders.groupby("order_hour", as_index=False)["margin"].mean()
    hours["colour"] = BLUE
    hours.loc[hours["margin"] < 0, "colour"] = RED

    fig = px.bar(hours, x="order_hour", y="margin", text_auto=".1f",
                 labels={"order_hour": "Hour of the day", "margin": "Rs per order"})
    fig.update_traces(marker_color=hours["colour"])
    fig.update_xaxes(dtick=1)
    return tidy(fig, 270)


# ---------- The other pages ----------

def answer_bars(answer):
    """The answer of the search bar. The first column goes across, the second column goes up."""
    across = answer.columns[0]
    up = answer.columns[1]
    answer["colour"] = BLUE
    answer.loc[answer[up] < 0, "colour"] = RED

    fig = px.bar(answer, x=across, y=up, text_auto=",", labels={up: up.replace("_", " ")})
    fig.update_traces(marker_color=answer["colour"])
    fig.update_xaxes(type="category", title="")
    return tidy(fig, 260)


def weekly_lift(weeks):
    """How many more night orders (%) the free delivery group placed in each week."""
    fig = px.line(weeks, x="week", y="lift", text=weeks["lift"].round(1), markers=True,
                  range_x=[0.7, 8.3], range_y=[-3, 43],
                  labels={"week": "Week after launch", "lift": "Extra night orders (%)"})
    fig.update_traces(textposition="top center", line_width=3, marker_size=9, line_color=BLUE)
    return tidy(fig, 330)


def before_after(customers):
    """Day orders per customer, before and after night delivery began."""
    customers.index = ["Never ordered at night", "Ordered at night"]
    customers.columns = ["8 weeks before", "8 weeks after"]
    fig = px.bar(customers, barmode="group", text_auto=".2f", color_discrete_sequence=[GREY, BLUE],
                 labels={"value": "Day orders per customer", "index": ""})
    return tidy(fig, 330)


def forecast_line(nights):
    """Night orders so far, and the forecast for the next 4 weeks."""
    fig = px.line(nights, x="date", y="orders", color="type", range_y=[0, 720], color_discrete_sequence=[BLUE, GOLD],
                  labels={"date": "", "orders": "Night orders"})
    fig.update_traces(line_width=3)
    return tidy(fig, 330)
