# Zippto Night Owl

Are Zippto's midnight to 4 AM orders making or losing money? This is my India AI Open Round 2 project (Data Analyst, Build).

**Live dashboard:** https://zippto-night-owl-ugu5txdzutfzlodkzu7a7s.streamlit.app

**Answer:** each night order loses Rs 21.52, while each day order makes Rs 97.17. Free delivery raised night orders by 14.85%, but the effect faded to zero by week 8 and cost more than it earned.

![The Overview page of the dashboard](report/overview.png)

## Where to find each part of the brief

| Part | Dashboard page | File |
|:--|:--|:--|
| Data quality | Data quality | [sql/1_clean.sql](sql/1_clean.sql) |
| Unit economics | Unit economics | [sql/2_margin.sql](sql/2_margin.sql) |
| 12 questions | 12 answers | [outputs/answers.md](outputs/answers.md) |
| Experiment | Experiment | [experiment.py](experiment.py) |
| Dashboard with filters and drill-down | Overview, Cities and stores | [app.py](app.py) |
| CFO memo, 1 page | CFO decision | Page 2 of [report/REPORT.pdf](report/REPORT.pdf) |
| How AI was used | AI use | Part 6 of the [report](report/REPORT.md#6-how-ai-was-used) |
| Bonus | Bonus | [bonus.py](bonus.py) |

## The code, in the order it runs

| File | Its job |
|:--|:--|
| [sql/1_clean.sql](sql/1_clean.sql) | Fix the times and city names, remove duplicates and test orders |
| [sql/2_margin.sql](sql/2_margin.sql) | Work out the margin of each order |
| [sql/3_questions.sql](sql/3_questions.sql) | Answer the 12 questions |
| [build.py](build.py) | Run the three SQL files, save the results and check them |
| [experiment.py](experiment.py) | Test whether free delivery worked, and whether the effect lasted |
| [bonus.py](bonus.py) | Day orders of night users, the 4-week forecast, and the search bar |
| [charts.py](charts.py) | Draw the charts |
| [app.py](app.py) | The Streamlit dashboard: one function for each page |
| [assets/style.css](assets/style.css) | The colours and spacing of the dashboard |

## Run it

You need Python 3.12 or newer.

```bash
pip install -r requirements.txt
streamlit run app.py
```

The cleaned orders are already in `data/orders_clean.parquet`, so the dashboard runs straight away.

To rebuild everything, download the [dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip), put its files in `data/`, then run:

```bash
python build.py
python experiment.py
```
