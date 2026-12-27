"""Build the small file the dashboard reads."""
import pandas as pd
from clean import load
o=load()[0]
o=o.merge(pd.read_csv('data/experiment_assignment.csv')[['customer_id','experiment_group']],how='left')
o['on_time']=o.delivered_minutes<=o.promised_minutes
o[['order_id','customer_id','store_id','city','ts','week','hour','gmv','refund','cm','on_time','experiment_group']].to_parquet('dashboard.parquet',index=False)
