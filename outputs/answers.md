# Answer table

## Q1. Delivered orders after cleaning
```sql
SELECT count(*) AS orders FROM o
```
```
 orders
 316981
```

## Q2. Net GMV by city since launch
```sql
SELECT city, round(sum(gmv)-sum(refund),2) AS net_gmv FROM o WHERE post GROUP BY city ORDER BY net_gmv DESC
```
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```

## Q3. Night share of orders (%)
```sql
SELECT round(100*avg(night::INT),2) AS night_pct FROM o WHERE post
```
```
 night_pct
     16.89
```

## Q4. AOV night vs day
```sql
SELECT night, round(avg(gmv),2) AS aov FROM o WHERE post GROUP BY night ORDER BY night
```
```
 night    aov
 False 575.30
  True 475.08
```

## Q5. On-time % night vs day
```sql
SELECT night, round(100*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time FROM o WHERE post GROUP BY night ORDER BY night
```
```
 night  on_time
 False    66.58
  True    80.31
```

## Q6. Contribution margin per order (Rs)
```sql
SELECT night, round(avg(cm),2) AS cm FROM o WHERE post GROUP BY night ORDER BY night
```
```
 night     cm
 False  97.17
  True -21.52
```

## Q7. City with most negative night CM per order
```sql
SELECT city, round(avg(cm),2) AS cm FROM o WHERE post AND night GROUP BY city ORDER BY cm
```
```
     city     cm
Hyderabad -52.14
 Gurugram -50.65
   Mumbai  -9.41
Bengaluru  -1.77
```

## Q8. Night repeat rate (%)
```sql
SELECT round(100*avg((n>=2)::INT),2) AS repeat_pct FROM (SELECT customer_id, count(*) n FROM o WHERE post AND night GROUP BY 1)
```
```
 repeat_pct
      85.72
```

## Q9. Refund rate % night vs day
```sql
SELECT night, round(100*sum(refund)/sum(gmv),2) AS refund_pct FROM o WHERE post GROUP BY night ORDER BY night
```
```
 night  refund_pct
 False        1.81
  True        2.72
```

## Q10. Duplicate rows removed (non-test)
```sql
SELECT sum(c-1) AS duplicates FROM (SELECT count(*) c FROM raw WHERE NOT is_test GROUP BY order_id, status)
```
```
 duplicates
     3685.0
```

## Q11. Raw rows stamped in UTC
```sql
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z'
```
```
 utc_rows
   102224
```

## Q12. Night orders per assigned user
```sql
WITH n AS (SELECT a.experiment_group g, a.customer_id, count(o.order_id) n FROM a LEFT JOIN o ON o.customer_id=a.customer_id AND o.post AND o.night GROUP BY 1,2),
 m AS (SELECT g, avg(n) x FROM n GROUP BY g)
 SELECT f.x AS free_delivery, c.x AS control, round(100*(f.x/c.x-1),2) AS lift_pct FROM m f, m c WHERE f.g='free_delivery' AND c.g='control'
```
```
 free_delivery  control  lift_pct
      0.746706 0.650129     14.85
```
