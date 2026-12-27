"""Cleaning: raw CSV -> one row per delivered order, IST timestamps."""
import pandas as pd, json
LAUNCH = pd.Timestamp('2026-09-28')
CITY = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai',
        'gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}

def load(path='data'):
    log = []
    o = pd.read_csv(f'{path}/orders.csv')
    step = lambda name, affected, fix: log.append(dict(issue=name, rows_affected=int(affected), fix=fix, rows_after=len(o)))
    step('Raw rows', 0, '-')
    utc = o.created_at.str.endswith('Z')
    ts = pd.to_datetime(o.created_at.str.replace('T',' ').str.rstrip('Z'))
    o['ts'] = ts.where(~utc, ts + pd.Timedelta(hours=5, minutes=30))
    step('UTC timestamps (legacy_pos) mixed with IST', utc.sum(), 'Added 5h30m')
    city = o.city.str.strip().str.lower().map(CITY)
    assert city.notna().all()
    n = (city != o.city).sum(); o['city'] = city
    step('City spelling variants', n, 'Mapped to 4 canonical names')
    n = o.is_test.sum(); o = o[~o.is_test]
    step('Test orders (C_TEST_QA)', n, 'Removed')
    n = o.duplicated(['order_id','status']).sum(); o = o.drop_duplicates(['order_id','status'])
    step('Duplicate rows (same order_id + status)', n, 'Kept one copy')
    ref = o[o.status=='REFUNDED']
    refunds = -ref.groupby(ref.order_id.str.removesuffix('-R')).gmv.sum()
    n = len(ref); o = o[o.status!='REFUNDED']
    step('Refunds stored as negative rows', n, 'Moved to a refund column on the parent order')
    n = (o.status=='CANCELLED').sum(); o = o[o.status=='DELIVERED'].copy()
    step('Cancelled orders', n, 'Excluded')
    o['refund'] = o.order_id.map(refunds).fillna(0)
    orphan = (~refunds.index.isin(o.order_id)).sum()
    log.append(dict(issue='Check: refunds with no delivered parent', rows_affected=int(orphan), fix='Reported only', rows_after=len(o)))

    c = json.load(open(f'{path}/cost_sheet.json'))
    rider = pd.read_csv(f'{path}/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
    o['hour'] = o.ts.dt.hour
    o['night'] = o.hour < 4
    o['post'] = o.ts >= LAUNCH
    o['week'] = (o.ts.dt.normalize() - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
    o['net_revenue'] = c['gross_margin_on_goods']*(o.gmv-o.discount) + o.delivery_fee
    o['rider_cost'] = o.hour.map(rider)
    o['packaging'] = c['packaging_cost_per_order']
    o['cm_variable'] = o.net_revenue - o.rider_cost - o.packaging
    stores = pd.read_csv(f'{path}/stores.csv')
    nights = pd.date_range(LAUNCH, o.ts.max().normalize())
    night_stores = stores[stores.night_enabled]
    store_cost = night_stores.groupby('city').size() * len(nights) * c['night_store_cost_per_store_per_night_inr']
    # spread the full store cost (incl. empty store-nights) over that city's night orders
    per_order = store_cost / o[o.night & o.post].groupby('city').size()
    o['store_cost'] = o.city.map(per_order).where(o.night & o.post, 0).fillna(0)
    o['cm'] = o.cm_variable - o.store_cost
    return o, pd.DataFrame(log), stores, nights, c
