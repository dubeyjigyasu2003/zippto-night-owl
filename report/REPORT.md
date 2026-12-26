# Zippto Night Owl: are late-night orders making or losing money?

**Short answer: they lose money.** After all costs, each night order (midnight to 4 AM IST) loses **Rs 21.52**, while each day order makes **Rs 97.17**. The main cause is the fixed cost of the night stores, which is shared by too few orders. Free delivery made it worse, and its effect was gone by week 8.

**Recommendation:** end free night delivery, keep nights in Bengaluru and Mumbai on a 4-week trial, and pause Gurugram and Hyderabad.

![The Overview page of the dashboard.](overview.png)

![The Experiment page: free delivery brought more night orders at first, but the effect was gone by week 8.](experiment.png)

## CFO memo

**Data:** 29,343 delivered night orders (midnight to 4 AM IST), 28 September to 22 November 2026

### Decision

**You are right that nights lose money today, but the fix is not to close every city.**

1. **End free night delivery now**, in all cities.
2. **Keep nights in Bengaluru and Mumbai** for 4 more weeks with the Rs 25 fee. Close any city that averages under 37 orders per store per night.
3. **Pause nights in Gurugram and Hyderabad.** Reopen only as a test with 2 stores per city instead of 4.

### Three pieces of evidence

**1. Each night order loses Rs 21.52. Each day order makes Rs 97.17.** Nights have lost Rs 6.3 lakh in 8 weeks. An average night order earns Rs 48.71 after rider and packaging, but the Rs 2,300 nightly store cost works out to Rs 70.23 per order.

**2. The loss is mostly in two cities.** Gurugram (Rs -50.65 per order) and Hyderabad (Rs -52.14) make up 84% of it. Their stores get about 23 orders a night. Bengaluru (Rs -1.77) and Mumbai (Rs -9.41) are much closer to break-even.

**3. Free delivery buys orders that do not last or pay.** It raised night orders by 14.85% overall, but the lift fell from 37% in week 1 to zero in week 8. There is no clear sign that it brought in more night customers, and it cut margin by Rs 12.48 per user.

### What to expect

If every user paid the fee and behaved like the control group, a store would need about 37 orders a night to break even:

| City | Orders per store per night | Profit per store per night (95% range) |
|:--|--:|--:|
| Bengaluru | 42.6 | Rs +337 (+189 to +484) |
| Mumbai | 36.7 | Rs -27 (-165 to +110) |
| Gurugram | 21.1 | Rs -1,011 (-1,115 to -907) |
| Hyderabad | 21.5 | Rs -941 (-1,049 to -834) |

### Risks

- **Refunds are not in these margins.** They average Rs 12.92 per night order. If Zippto loses that money in full, Bengaluru is also loss-making, so refunds need fixing first.
- **Night customers may leave when it pauses.** 85.7% of them ordered at night more than once. We have not measured how many would also stop ordering by day.
- **The 2-store test is a guess.** It works only if nearly all orders move to the remaining stores.
- **Eight weeks is short.** Festivals or weather could change demand.

## 1. Data quality

The raw file has 340,249 rows. After cleaning, 316,981 delivered orders remain.

| Step | Rows before | Rows removed | Rows after |
|:--|--:|--:|--:|
| Remove duplicates | 340,249 | 3,702 | 336,547 |
| Remove test orders | 336,547 | 900 | 335,647 |
| Remove cancelled orders | 335,647 | 8,661 | 326,986 |
| Move refund rows to their own table | 326,986 | 10,005 | **316,981** |

The next table counts rows in the **raw** file, before duplicates are removed, so some numbers are slightly higher than above.

| Problem | Raw rows | Fix | Without the fix |
|:--|--:|:--|:--|
| Duplicate order rows | 3,702 extra | Keep one row per order | Orders and GMV are counted twice |
| UTC and IST times mixed | 102,224 | Add 5 hours 30 minutes to the UTC times | 23,928 night orders instead of 29,343 |
| Different spellings of the city, hidden spaces | 102,359 | Trim, make lower case, map to 4 names | City totals are split |
| Test orders | 917 | Remove | Rs 1 orders lower the average order value |
| Refunds stored as negative rows | 10,128 | Link each one to its order by `order_id` | Refunds are counted as extra orders |
| Cancelled orders | 8,793 | Remove | Orders that never arrived are counted as sales |

**Three details worth knowing**

- The order of the steps matters. Two copies of the same order can have different times (one UTC, one IST) or different city spellings. They look different until those are fixed, so duplicates are removed after the fixes.
- Night delivery did not exist before 28 September. After the time fix there are **zero** night orders before that date, which confirms the fix.
- A refund row has a later time than its order. Linking by `order_id` keeps the refund with the hour of the order.

Empty promo codes, and empty delivery times on cancelled and refund rows, are expected, so they were left alone.

## 2. Unit economics

**Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - night store cost**

| Average order since launch | Night | Day |
|:--|--:|--:|
| GMV | 475.08 | 575.30 |
| Discount | -10.84 | -11.73 |
| **Net revenue after discount** | **464.24** | **563.57** |
| 22% of net revenue | 102.13 | 123.99 |
| Delivery fee | +11.58 | +15.00 |
| Rider cost | -58.00 | -34.81 |
| Packaging | -7.00 | -7.00 |
| **Margin before store cost** | **48.71** | **97.17** |
| Night store cost | -70.23 | 0.00 |
| **Margin per order** | **-21.52** | **97.17** |

**How the store cost works.** Each of the 16 night stores costs Rs 2,300 for each of the 56 nights, which is Rs 20,60,800. The orders of a store on one night share that night's cost equally. Every store had at least 10 orders every night, so the full cost is charged.

**Margin per order by city and hour band (Rs)**

| City | Night 00-04 | Morning 04-12 | Afternoon 12-17 | Evening 17-22 | Late evening 22-24 |
|:-----|------:|------:|------:|------:|--------:|
| Bengaluru | **-1.77** | 97.70 | 99.50 | 96.97 | 88.85 |
| Mumbai | **-9.41** | 97.62 | 98.39 | 97.74 | 90.41 |
| Gurugram | **-50.65** | 98.12 | 99.33 | 98.04 | 90.26 |
| Hyderabad | **-52.14** | 96.94 | 98.11 | 97.99 | 91.37 |

**Are night orders margin-positive? No, not in any city.** Before store cost they earn almost the same everywhere (Rs 48 to 50). The gap between cities comes from the number of orders: about 45 per store per night in Bengaluru, 40 in Mumbai and 23 in the other two.

**What about refunds?** The brief's margin formula leaves them out. They average Rs 12.92 per night order. If Zippto loses only its 22% share of that, the night margin is Rs -24.36. If it loses all of it, the margin is Rs -34.44. The conclusion does not change.

## 3. The 12 questions

Each answer is shown with its query in `outputs/answers.md`, at the end of the PDF, and on the "12 answers" page of the dashboard.

| # | Question | Answer |
|:-|:--------------|:---------------------------|
| 1 | Delivered orders after cleaning | **316,981** |
| 2 | Net GMV by city since launch | **1. Bengaluru 32,123,771.74; 2. Mumbai 29,164,027.49; 3. Gurugram 17,017,372.66; 4. Hyderabad 16,815,852.52** |
| 3 | Night share of orders | **16.89%** (29,343 of 173,726) |
| 4 | Average order value | **Night 475.08, day 575.30** |
| 5 | On-time % | **Night 80.31%, day 66.58%** |
| 6 | Margin per order | **Night -21.52, day 97.17** |
| 7 | Most negative city at night | **Hyderabad, -52.14** |
| 8 | Night repeat rate | **85.72%** (7,687 of 8,968) |
| 9 | Refund rate | **Night 2.72%, day 1.81%** |
| 10 | Duplicate rows removed | **3,702** |
| 11 | Raw rows in UTC | **102,224** |
| 12 | Night orders per assigned user | **Free delivery 0.7467, control 0.6501, lift 14.85%** |

On-time is better at night partly because the promise is easier: 15 minutes instead of 10.

## 4. Experiment

Half of the 42,000 users got free night delivery. The other half, the control group, paid Rs 25.

**Were the groups alike at the start?** Mostly yes.

| Check | Free delivery | Control | p-value |
|:--|--:|--:|--:|
| Users | 21,098 | 20,902 | 0.34 |
| City mix | | | 0.49 |
| Orders per user before launch | 3.408 | 3.414 | 0.83 |
| Days since signup | 253.6 | 256.6 | **0.009** |

A large p-value means that luck can explain the gap. Days since signup differ by 3 days, which is more than luck would usually give. But 3 days out of about 255 is small, and both groups ordered equally often before the launch, so it is unlikely to explain the result. The fee was also applied correctly: every night order in the free group had a zero fee, and every night order in the control group paid Rs 25.

**What did free delivery change?**

| Measure since launch | Free delivery | Control | Difference (95% range) | p-value |
|:-----------------------|-------:|------:|:----------------------|-----:|
| Conversion: users with a night order | 21.53% | 21.18% | +0.35 points (-0.43 to +1.14) | 0.38 |
| Frequency: night orders per user | 0.747 | 0.650 | **+0.097 (+0.067 to +0.126)** | < 0.001 |
| Average night order value | 473.89 | 474.34 | -0.45 (-6.45 to +5.56) | 0.88 |
| Night margin per user, before store cost | 27.82 | 40.30 | **-12.48 (-14.16 to -10.80)** | < 0.001 |
| Day orders per user | 3.454 | 3.421 | +0.033 (-0.026 to +0.091) | 0.28 |

- Free delivery brought **14.85% more night orders** (0.7467 against 0.6501 per user).
- They came from night customers ordering more often. There is no clear sign of more night customers or bigger baskets.
- It lost money. A free order earns Rs 37.26 before store cost, and a paid one Rs 61.99. Free delivery needed about 66% more orders to make up for that, and it got 15%.
- There is no clear sign that it raised day orders, which is what the habit argument would need.

**Did the effect last? No.** The lift fell from 36.6% in week 1 to 0.0% in week 8 (all weeks are in `outputs/weekly_lift.csv`).

| Night orders per user | Free delivery | Control | Difference (95% range) | p-value |
|:-----------------------|-------:|------:|:----------------------|-----:|
| Weeks 1 and 2 | 0.209 | 0.158 | **+0.050 (+0.040 to +0.061)** | < 0.001 |
| Weeks 7 and 8 | 0.172 | 0.166 | +0.006 (-0.004 to +0.016) | 0.23 |
| Change between them | -0.037 | +0.008 | **-0.044 (-0.056 to -0.033)** | < 0.001 |

The free group ordered less over time, while the control group did not. That is a novelty effect. So the 14.85% average overstates what free delivery would bring from here.

**What if everyone paid the fee?** The control group shows how people order when they pay. Applying that to all users gives the table in the CFO memo: Bengaluru makes a profit, Mumbai is about break-even, and Gurugram and Hyderabad still lose money. With 2 stores instead of 4, those two would get about 42 orders per store, above the 37 needed, but only if nearly all customers accept the other stores. That is why it is a test and not a promise.

**How it was tested**

- Every assigned user is counted, including those who never ordered at night. Looking only at buyers would break the random split.
- Each measure is first worked out for each user, because the orders of one person are not independent. Then a t-test compares the two group averages.

**Could the result be wrong?**

- The gap in days since signup could be a sign of a small problem in the random split.
- Several measures were tested, so one could look significant by luck. The main effects are far too strong for that.
- Friends or family in different groups could share an account or influence each other.
- Eight weeks cannot show what happens over a longer time.

## 5. Bonus

**Do night users order more during the day too? No.** This compares each customer's day orders in the 8 weeks before night delivery and the 8 weeks after. Only customers who signed up before week 1 are counted, so everyone has the full 16 weeks.

| Customers | Day orders before | Day orders after |
|:--|--:|--:|
| Ordered at night | 3.45 | 3.44 |
| Never ordered at night | 3.40 | 3.44 |

Night users order about as much by day as everyone else, and that did not rise. It did not fall either, so there is no sign that night orders were taken from the day.

**Night orders in the next 4 weeks: about 14,152, or 505 a night.** The rule is that every night will be like the average night of the last week. To choose the rule, weeks 5 to 8 were hidden and then predicted in three ways:

| Weeks averaged | Average miss per night |
|--:|--:|
| 4 | 5.9% |
| 2 | 3.8% |
| **1** | **3.0%** |

A miss of 3.0% is about 15 orders a night. The forecast assumes that nothing changes. If Gurugram and Hyderabad pause, Bengaluru and Mumbai alone would bring about 9,336 orders.

**Ask the data.** The Overview and Bonus pages have a search bar. It looks for words it knows, such as "margin", "night" or "city", builds a SQL query, and shows both the answer and the query. When a question is too hard for it, it says so. It is not an AI model.

## 6. How AI was used

I used Claude Code (Claude Opus 5.6) for this project. The brief allows it.

**Where AI helped**

- Exploring the raw files and finding the data problems
- Writing the SQL, the Python, the dashboard and the first draft of this report
- Designing the look of the dashboard
- Choosing the statistical tests for the experiment

**How the work was checked**

- **The main night numbers are worked out twice.** `build.py` cleans the raw file again in pandas, without the SQL, and gets the same number of night orders, order value, margin and on-time %.
- **Claude worked out 167 numbers of this report again** with separate code. All of them match.
- **The search bar was tested with about 60 questions.** It read "calculate" as "late". That is fixed now.
- **I tested the live dashboard.** I typed only "Hyderabad" and got no answer. Now it shows the margin.
- **A check from the business itself:** there are 0 night orders before 28 September, when nights began.
- **City names match the city of the store**, which comes from a different file.
- **The store cost adds up:** all orders together carry 16 stores x 56 nights x Rs 2,300 = Rs 20,60,800.

`build.py` stops with an error if one of the last three is not true.

**One place AI was wrong**

- **What happened:** in its first check of the city column, the AI wrote a rule that listed the spellings of Bengaluru, Mumbai and Hyderabad, and sent *everything else* to Gurugram. Some values have hidden spaces, such as `" bengaluru "`, so they did not match and fell into "everything else". **20,665 rows from Bengaluru and Hyderabad were labelled Gurugram**, with no error message.
- **How it was caught:** the city was compared with the city of the store that served the order. 11,624 rows from Bengaluru stores and 9,041 from Hyderabad stores said "Gurugram".
- **The fix:** the final SQL trims the spaces first and has no "everything else" rule. An unknown spelling now becomes empty, and `build.py` stops.
- **Lesson:** a rule that catches everything else hides mistakes. Check results against a second source.

## 7. Limits

- Margins use the cost sheet only. App, support and marketing costs are not included.
- Cancelled orders may still have had rider costs, which the data does not show.
- The forecast was tested on one 4-week period only.
- The ranges in the "What to expect" table cover customer behaviour only, not changes in cost or demand.
