# -*- coding: utf-8 -*-
import pandas as pd, numpy as np
SRC='/home/user/sanadat.xls'

# ---- receipts: check skipped rows & workbook grand totals ----
rec = pd.read_excel(SRC, sheet_name='اسناد قبض 1', engine='calamine', header=None)
rec.columns=['م','يمني','سعودي','دولار','رقم_السند','التاريخ','العميل','العنوان','نوع_الاستلام','التحويل','رقم_الحوالة','المستلم','ملاحظة']
rec=rec.iloc[1:]
rn=rec[pd.to_numeric(rec['رقم_السند'],errors='coerce').notna()].copy()
tot_rows=rec[rec['م']=='الإجمالي']
print('page-total rows:',len(tot_rows))
print('workbook grand totals (sum of page totals):')
print(tot_rows[['يمني','سعودي','دولار']].apply(pd.to_numeric,errors='coerce').sum())

def has_amt(r):
    return any(pd.notna(r[c]) and isinstance(r[c],(int,float,np.integer,np.floating)) and r[c]!=0 for c in ['يمني','سعودي','دولار'])
rn['has_amt']=rn.apply(has_amt,axis=1)
rn['has_date']=pd.to_datetime(rn['التاريخ'],errors='coerce').notna()
print('sanad rows: amt&date', int((rn.has_amt&rn.has_date).sum()),
      '| amt no-date', int((rn.has_amt&~rn.has_date).sum()),
      '| date no-amt', int((~rn.has_amt&rn.has_date).sum()),
      '| neither', int((~rn.has_amt&~rn.has_date).sum()))
print(rn[rn.has_amt&~rn.has_date][['يمني','سعودي','دولار','التاريخ','العميل']].head(6).to_string())
# types of date values
print('date dtype samples:', rn['التاريخ'].dropna().map(type).value_counts().head())

# ---- invoices: mixed-currency inspection, string dates ----
inv=pd.read_excel(SRC,sheet_name='فواتير مبيعات',engine='calamine',header=None)
inv.columns=['الدفتر','متبقي_ي','متبقي_س','متبقي_د','واصل_ي','واصل_س','واصل_د','قيمة_ي','قيمة_س','قيمة_د','العميل','رقم_الفاتورة','النوع','التاريخ','الخصم','X15','ملاحظة'][:17]
i=inv[pd.to_numeric(inv['رقم_الفاتورة'],errors='coerce').notna()].copy()
for c in inv.columns[:10]:
    i[c]=pd.to_numeric(i[c],errors='coerce')
i['الخصم']=pd.to_numeric(i['الخصم'],errors='coerce')
i['date_str']=i['التاريخ'].map(lambda x: isinstance(x,str))
print('string-date invoice rows:', int(i.date_str.sum()))
print(i[i.date_str]['التاريخ'].head(5).tolist())
# rows with paid amount in currency different from invoice currency
def nz(*cols):
    return [(c,v) for c,v in cols if pd.notna(v) and v!=0]
cnt=0; samples=[]
for _,r in i.iterrows():
    q=nz(('يمني',r['قيمة_ي']),('سعودي',r['قيمة_س']),('دولار',r['قيمة_د']))
    w=nz(('يمني',r['واصل_ي']),('سعودي',r['واصل_س']),('دولار',r['واصل_د']))
    if q and w and q[0][0]!=w[0][0]:
        cnt+=1
        if len(samples)<5: samples.append((r['رقم_الفاتورة'],q,w))
print('invoice rows where paid currency != invoice currency:',cnt)
for s in samples: print('  ex:',s)
# rows with paid in MULTIPLE currencies
cnt2=0
for _,r in i.iterrows():
    w=[v for c,v in nz(('ي',r['واصل_ي']),('س',r['واصل_س']),('د',r['واصل_د']))]
    if len(w)>1: cnt2+=1
print('invoice rows paid in >1 currency:',cnt2)
# invoice value in >1 currency?
cnt3=sum(1 for _,r in i.iterrows() if len([v for c,v in nz(('ي',r['قيمة_ي']),('س',r['قيمة_س']),('د',r['قيمة_د']))])>1)
print('invoice rows with value in >1 currency:',cnt3)
# discount currency check: rows with discount but zero invoice value in all currencies?
dd=i[i['الخصم']!=0]
print('rows with discount:',len(dd))
print(dd[['قيمة_ي','قيمة_س','قيمة_د','الخصم']].head(3).to_string())
# invoice totals per currency from numeric cols (authoritative)
print('GRAND invoice totals (numeric cols):')
print(i[['قيمة_ي','قيمة_س','قيمة_د','واصل_ي','واصل_س','واصل_د','الخصم']].sum())
# workbook totals row
ti=inv[inv['الدفتر']=='الإجمالي']
print('workbook invoice totals row:', ti[['متبقي_ي','متبقي_س','متبقي_د','واصل_ي','واصل_س','واصل_د','قيمة_ي','قيمة_س','قيمة_د','الخصم']].apply(pd.to_numeric,errors='coerce').sum().to_dict())
print('num workbook totals rows in invoices sheet:',len(ti))
