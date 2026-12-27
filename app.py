import pandas as pd, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
@st.cache_data
def load():
    d = pd.read_parquet('dashboard.parquet')
    d['band'] = pd.cut(d.hour, [-1,3,7,11,15,19,23], labels=['00-04 (night)','04-08','08-12','12-16','16-20','20-24']).astype(str)
    return d
d = load()
st.title('Zippto Night Owl')
for col, label in [('city','City'),('band','Hour band'),('week','Week'),('experiment_group','Experiment group')]:
    opts = sorted(d[col].dropna().unique())
    pick = st.sidebar.multiselect(label, opts, help='Empty means all')
    if pick: d = d[d[col].isin(pick)]
st.sidebar.caption('Night store cost applies to night orders from week 9. CM excludes refunds.')
if d.empty: st.warning('No orders match these filters.'); st.stop()
k = st.columns(6)
k[0].metric('Orders', f'{len(d):,}')
k[1].metric('GMV (Rs)', f'{d.gmv.sum()/1e7:.2f} Cr')
k[2].metric('AOV (Rs)', f'{d.gmv.mean():.0f}')
k[3].metric('CM per order (Rs)', f'{d.cm.mean():.2f}')
k[4].metric('Repeat rate', f'{d.customer_id.value_counts().ge(2).mean():.1%}')
k[5].metric('On-time', f'{d.on_time.mean():.1%}')
by = st.selectbox('Break down by', ['week','city','band','experiment_group'])
g = d.groupby(by).agg(orders=('order_id','size'), gmv=('gmv','sum'), aov=('gmv','mean'), cm_per_order=('cm','mean'), on_time=('on_time','mean'))
g['repeat_rate'] = d.groupby([by,'customer_id']).size().ge(2).groupby(level=0).mean()
for c, m in zip(st.columns(2)*2, ['orders','cm_per_order','aov','on_time']):
    c.subheader(m); c.bar_chart(g[m])
st.dataframe(g.round(2))
st.subheader('Drill-down: city → store → orders')
city = st.selectbox('City', sorted(d.city.unique()))
x = d[d.city == city]
st.dataframe(x.groupby('store_id').agg(orders=('order_id','size'), aov=('gmv','mean'), cm_per_order=('cm','mean'), on_time=('on_time','mean')).round(2))
store = st.selectbox('Store', sorted(x.store_id.unique()))
st.dataframe(x[x.store_id == store].sort_values('ts', ascending=False).head(500))
