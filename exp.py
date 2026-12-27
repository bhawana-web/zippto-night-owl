import pandas as pd, numpy as np
from scipy import stats
from clean import *

def users(o,a):
    P=o[o.post]; N=P[P.night]; pre=o[~o.post]
    u=a.set_index('customer_id').copy()
    def add(name,s): u[name]=s.reindex(u.index).fillna(0)
    add('night_orders',N.groupby('customer_id').size()); u['converted']=(u.night_orders>0).astype(float)
    add('day_orders',P[~P.night].groupby('customer_id').size())
    add('all_orders',P.groupby('customer_id').size())
    add('night_margin',N.groupby('customer_id').cm_variable.sum())
    add('total_margin',P.assign(m=P.cm_variable-P.refund).groupby('customer_id').m.sum())
    add('pre_orders',pre.groupby('customer_id').size())
    add('pre_gmv',pre.groupby('customer_id').gmv.sum())
    u['night_aov']=N.groupby('customer_id').gmv.mean()  # NaN for non-buyers
    return u

def compare(u,cols):
    rows=[]
    for c in cols:
        x=u[u.experiment_group=='free_delivery'][c].dropna(); y=u[u.experiment_group=='control'][c].dropna()
        d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
        rows.append(dict(metric=c,free=x.mean(),control=y.mean(),diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,
                         lift_pct=d/y.mean()*100 if y.mean() else np.nan,p_value=stats.ttest_ind(x,y,equal_var=False).pvalue))
    return pd.DataFrame(rows)

def weekly(o,a):
    N=o[o.post&o.night].merge(a[['customer_id','experiment_group']])
    w=N.groupby(['week','experiment_group']).size().unstack()/a.experiment_group.value_counts()
    w['lift_pct']=(w.free_delivery/w.control-1)*100
    return w
