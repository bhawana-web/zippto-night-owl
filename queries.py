"""The 12 questions as SQL (DuckDB) on the cleaned table `o`."""
import duckdb, pandas as pd
from clean import load
o, log, stores, nights, cost = load()
raw = pd.read_csv('data/orders.csv')
a = pd.read_csv('data/experiment_assignment.csv')
db = duckdb.connect()
for n, t in dict(o=o, raw=raw, a=a).items(): db.register(n, t)
Q = [
("Delivered orders after cleaning", "SELECT count(*) AS orders FROM o"),
("Net GMV by city since launch", "SELECT city, round(sum(gmv)-sum(refund),2) AS net_gmv FROM o WHERE post GROUP BY city ORDER BY net_gmv DESC"),
("Night share of orders (%)", "SELECT round(100*avg(night::INT),2) AS night_pct FROM o WHERE post"),
("AOV night vs day", "SELECT night, round(avg(gmv),2) AS aov FROM o WHERE post GROUP BY night ORDER BY night"),
("On-time % night vs day", "SELECT night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time FROM o WHERE post GROUP BY night ORDER BY night"),
("Contribution margin per order (Rs)", "SELECT night, round(avg(cm),2) AS cm FROM o WHERE post GROUP BY night ORDER BY night"),
("City with most negative night CM per order", "SELECT city, round(avg(cm),2) AS cm FROM o WHERE post AND night GROUP BY city ORDER BY cm"),
("Night repeat rate (%)", "SELECT round(100*avg((n>=2)::INT),2) AS repeat_pct FROM (SELECT customer_id, count(*) n FROM o WHERE post AND night GROUP BY 1)"),
("Refund rate % night vs day", "SELECT night, round(100*sum(refund)/sum(gmv),2) AS refund_pct FROM o WHERE post GROUP BY night ORDER BY night"),
("Duplicate rows removed (non-test)", "SELECT sum(c-1) AS duplicates FROM (SELECT count(*) c FROM raw WHERE NOT is_test GROUP BY order_id, status)"),
("Raw rows stamped in UTC", "SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z'"),
("Night orders per assigned user", """WITH n AS (SELECT a.experiment_group g, a.customer_id, count(o.order_id) n FROM a LEFT JOIN o ON o.customer_id=a.customer_id AND o.post AND o.night GROUP BY 1,2),
 m AS (SELECT g, avg(n) x FROM n GROUP BY g)
 SELECT f.x AS free_delivery, c.x AS control, round(100*(f.x/c.x-1),2) AS lift_pct FROM m f, m c WHERE f.g='free_delivery' AND c.g='control'"""),
]
def run():
    return [(i, q, sql, db.execute(sql).df()) for i, (q, sql) in enumerate(Q, 1)]
if __name__ == '__main__':
    md = "# Answer table\n"
    for i, q, sql, df in run():
        md += f"\n## Q{i}. {q}\n```sql\n{sql}\n```\n```\n{df.to_string(index=False)}\n```\n"
    open('outputs/answers.md','w').write(md); print(md)
