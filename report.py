import pandas as pd, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy import stats
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from queries import run, o, log, a, stores, nights, cost
from exp import users, compare, weekly
S=getSampleStyleSheet(); H=lambda t:Paragraph(t,S['Heading2']); P=lambda t:Paragraph(t,S['BodyText']); B=lambda t:Paragraph(t,S['BodyText'],bulletText='•')
def T(df,w=None):
    c=S['BodyText'].clone('c',fontSize=7.5,leading=9)
    d=[[Paragraph(f'<b>{x}</b>',c) for x in df.columns]]+[[Paragraph(f'{v:.3g}' if isinstance(v,float) and abs(v)<1 else f'{v:,.2f}' if isinstance(v,float) else str(v),c) for v in r] for r in df.astype(object).values]
    return Table(d,colWidths=w,style=[('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8f0')),('VALIGN',(0,0),(-1,-1),'TOP')],repeatRows=1)
post=o[o.post]; night=post[post.night]
band=pd.cut(post.hour,[-1,3,7,11,15,19,23],labels=['00-04','04-08','08-12','12-16','16-20','20-24'])
cols=['gmv','discount','net_revenue','rider_cost','packaging','store_cost','cm']
econ=post.groupby(['city',band],observed=True)[cols].mean().round(2).reset_index().rename(columns={'hour':'band'})
u=users(o,a); e=compare(u,['pre_orders','pre_gmv','converted','night_orders','night_aov','day_orders','all_orders','night_margin','total_margin'])
w=weekly(o,a); w.round(3).to_csv('outputs/weekly_lift.csv'); e.to_csv('outputs/experiment.csv',index=False); econ.to_csv('outputs/unit_economics.csv',index=False); log.to_csv('outputs/cleaning_log.csv',index=False)
srm=stats.chisquare(a.experiment_group.value_counts()).pvalue
cu=pd.read_csv('data/customers.csv').merge(a); citp=stats.chi2_contingency(pd.crosstab(cu.city,cu.experiment_group)).pvalue
w.lift_pct.plot(marker='o',figsize=(7,2.6),title='Free delivery lift in night orders per user (%)'); plt.axhline(0,c='grey',lw=.8); plt.tight_layout(); plt.savefig('outputs/novelty.png',dpi=160); plt.close()
# forecast: linear trend on 8 weekly totals
y=night.groupby('week').size(); x=y.index.values; fit=stats.linregress(x,y.values); res=y.values-(fit.intercept+fit.slope*x); fw=np.arange(17,21)
band95=stats.t.ppf(.975,len(x)-2)*res.std(ddof=2)*np.sqrt(1+1/len(x)+(fw-x.mean())**2/((x-x.mean())**2).sum())
fc=pd.DataFrame(dict(week=fw,forecast=(fit.intercept+fit.slope*fw).round(),low=(fit.intercept+fit.slope*fw-band95).round(),high=(fit.intercept+fit.slope*fw+band95).round()))
# scenario: fee restored for everyone, control-group behaviour
ctl=night.merge(a).query("experiment_group=='control'")
n_all=len(ctl)/(a.experiment_group=='control').sum()*len(a); vm=ctl.cm_variable.mean(); fixed=night.store_cost.sum()
now=night.cm.sum(); scen=n_all*vm-fixed

r=[Paragraph('Zippto Night Owl: are night orders making or losing money?',S['Title']),
P(f'<b>Answer:</b> losing. Night orders since launch average Rs {night.cm.mean():.2f} contribution per order (day: Rs {post[~post.night].cm.mean():.2f}), a total of Rs {now/1e5:.2f} lakh over 8 weeks. They are positive (Rs {night.cm_variable.mean():.2f}) only before night store cost.'),
H('M1. Data quality'),T(log,[180,60,180,60]),P('Rows affected are counted in the order applied. Each duplicate pair matched on time (after UTC conversion), customer, store, GMV and discount. Refund rows carry an "-R" suffix on order_id, removed to link them to the parent order.'),
H('M2. Unit economics'),P('CM = 22% x (GMV - discount) + delivery fee - rider - Rs 7 packaging - night store cost. Store cost (Rs 2,300 per night-enabled store per night, empty nights included) is spread over that city’s night orders. Refunds are not deducted, following the cost sheet formula. If refunded value is deducted in full, night CM is Rs '+f'{(night.cm-night.refund).mean():.2f} and day Rs {(post[~post.night].cm-post[~post.night].refund).mean():.2f}.'),
T(econ,[60,35,50,45,55,45,50,45,45]),H('M3. The 12 questions')]
for i,q,sql,df in run():
    r+= [P(f'<b>Q{i}. {q}</b>'),T(df),Paragraph(sql.replace('<','&lt;').replace('>','&gt;'),S['Code'].clone('s',fontSize=6,leading=7)) if len(sql)<95 else Preformatted(sql,S['Code'].clone('s2',fontSize=6,leading=7),maxLineLength=110)]
er=e.copy(); er.columns=['metric','free','control','diff','CI low','CI high','lift %','p']
r+=[H('M4. Experiment readout'),P(f'Randomisation: {int((a.experiment_group=="free_delivery").sum()):,} free vs {int((a.experiment_group=="control").sum()):,} control. Sample-ratio p = {srm:.2f}, city balance p = {citp:.2f}, pre-launch orders and GMV do not differ. Metrics are per assigned user except night_aov (buyers only). Welch test, 95% CI. total_margin deducts refunds and excludes fixed store cost.'),T(er,[75,48,48,48,48,48,45,55]),
Image('outputs/novelty.png',width=460,height=171),
P(f'Lift fell from {w.lift_pct.iloc[0]:.0f}% in week 9 to {w.lift_pct.iloc[-1]:.0f}% in week 16: a novelty effect. Conversion and AOV did not move significantly. Day orders did not move significantly, so there is no evidence of a wider habit. Margin per user fell.'),
H('M5. Dashboard'),P('Live link: https://zippto-night-owl-fbdwdilxzpptaacswxhxx8.streamlit.app/'),
H('M7. AI judgment'),B('AI (Claude) helped profile the data and write the cleaning code, SQL, experiment analysis, dashboard and drafts of this report.'),B('Checks: row counts after each cleaning step, field-by-field comparison of duplicate pairs, an orphan-refund check, sample-ratio and pre-period balance tests.'),B('Where AI was wrong: its first pipeline matched refunds on raw order_id and returned a 0% refund rate with all 10,005 refunds orphaned. The "-R" suffix was the cause. Fixed and re-run.'),
H('Bonus'),P('Night users placed about the same number of day orders after launch as other customers (3.44 vs 3.44), and pre-launch orders were also similar (3.45 vs 3.40). This comparison is observational.'),P('4-week night order forecast (linear trend on 8 weeks; rough, 95% interval):'),T(fc)]
SimpleDocTemplate('report.pdf',leftMargin=40,rightMargin=40).build(r)

c=night.groupby('city').cm.mean()
m=[Paragraph('CFO memo: Zippto night delivery',S['Title']),H('Decision'),P('<b>End free night delivery now. Keep nights in Bengaluru and Mumbai on a fee for an 8-week trial. Consolidate night stores in Gurugram and Hyderabad, and close nights there if they stay negative.</b>'),
H('Evidence'),B(f'Nights lose money: Rs {night.cm.mean():.2f} per order, Rs {now/1e5:.2f} lakh in 8 weeks, against Rs {post[~post.night].cm.mean():.2f} profit per day order. Variable margin is positive (Rs {night.cm_variable.mean():.2f}), so store cost and order density decide it.'),
B(f'Losses are concentrated: per night order Hyderabad Rs {c.Hyderabad:.0f}, Gurugram Rs {c.Gurugram:.0f}, Mumbai Rs {c.Mumbai:.0f}, Bengaluru Rs {c.Bengaluru:.0f}.'),
B(f'Free delivery does not pay or last: night orders +{e.lift_pct[3]:.1f}% overall but {w.lift_pct.iloc[0]:.0f}% in week 9 and {w.lift_pct.iloc[-1]:.0f}% in week 16; margin per assigned user {e.lift_pct[8]:.1f}%; no significant rise in day orders.'),
H('What the fee alone does'),P(f'If everyone behaved like the control group, the 8-week night result would be about Rs {scen/1e5:.2f} lakh instead of Rs {now/1e5:.2f} lakh. Still negative, so the store footprint must change too.'),
H('Risks and limits'),B('Fewer stores may mean slower delivery and lost demand. This was not tested.'),B('Only 8 weeks of night data. A habit could appear later, and repeat rate is high (85.7% of night customers ordered twice or more).'),B('No group was without night delivery, so shifting of day orders into night cannot be fully measured.'),B('Novelty is read from weekly point estimates; single weeks are noisy.'),
H('Next check'),P('After 8 weeks, keep a city only if night contribution per order, including store cost, is at or above zero.')]
SimpleDocTemplate('cfo_memo.pdf').build(m)
print(fc,now,scen,vm,n_all,e.lift_pct.round(1).tolist())
