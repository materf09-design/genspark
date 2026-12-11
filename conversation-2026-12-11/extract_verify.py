# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np

SRC = '/home/user/sanadat.xls'

# ---------- receipts (اسناد قبض) ----------
rec = pd.read_excel(SRC, sheet_name='اسناد قبض 1', engine='calamine', header=None)
rec.columns = ['م','يمني','سعودي','دولار','رقم_السند','التاريخ','العميل','العنوان','نوع_الاستلام','التحويل','رقم_الحوالة','المستلم','ملاحظة']
rec = rec.iloc[1:]  # drop header text row
rec_num = rec[pd.to_numeric(rec['رقم_السند'], errors='coerce').notna()].copy()
print('receipt rows with numeric sanad no:', len(rec_num))

def first_amt(row, cols):
    for c in cols:
        v = row[c]
        if pd.notna(v) and isinstance(v,(int,float,np.integer,np.floating)) and v != 0:
            return float(v), c
    return None, None

receipts = []
skipped = 0
for _, r in rec_num.iterrows():
    amt, cur = first_amt(r, ['يمني','سعودي','دولار'])
    d = pd.to_datetime(r['التاريخ'], errors='coerce')
    if amt is None or pd.isna(d):
        skipped += 1
        continue
    receipts.append({'التاريخ': d, 'رقم': r['رقم_السند'], 'العميل': str(r['العميل']).strip() if pd.notna(r['العميل']) else '',
                     'العملة': cur, 'المبلغ': amt,
                     'بيان': 'سند قبض رقم %g' % r['رقم_السند'] + ((' - ' + str(r['نوع_الاستلام']).strip()) if pd.notna(r['نوع_الاستلام']) and str(r['نوع_الاستلام']).strip() else '') + ((' عبر ' + str(r['التحويل']).strip()) if pd.notna(r['التحويل']) and str(r['التحويل']).strip() else '')})
print('valid receipts:', len(receipts), '| skipped (no amount/date):', skipped)
rec_df = pd.DataFrame(receipts)
rec_tot = rec_df.groupby('العملة')['المبلغ'].sum()
print('receipts totals by currency:'); print(rec_tot)

# compare with workbook's own totals row
last = rec[rec['م'] == 'الإجمالي']
print('workbook totals row:'); print(last[['يمني','سعودي','دولار']])

# ---------- invoices (فواتير مبيعات) ----------
inv = pd.read_excel(SRC, sheet_name='فواتير مبيعات', engine='calamine', header=None)
inv.columns = ['الدفتر','متبقي_ي','متبقي_س','متبقي_د','واصل_ي','واصل_س','واصل_د','قيمة_ي','قيمة_س','قيمة_د','العميل','رقم_الفاتورة','النوع','التاريخ','الخصم','X15','ملاحظة'][:inv.shape[1]]
inv_num = inv[pd.to_numeric(inv['رقم_الفاتورة'], errors='coerce').notna()].copy()
print('invoice rows with numeric invoice no:', len(inv_num))

invoices = []
skip2 = 0
mismatch = 0
for _, r in inv_num.iterrows():
    q, qcur = first_amt(r, ['قيمة_ي','قيمة_س','قيمة_د'])
    w, wcur = first_amt(r, ['واصل_ي','واصل_س','واصل_د'])
    d = pd.to_datetime(r['التاريخ'], errors='coerce')
    cust = str(r['العميل']).strip() if pd.notna(r['العميل']) else ''
    if q is None and w is None:
        skip2 += 1
        continue
    cur = qcur if q is not None else wcur
    # currency consistency
    if q is not None and w is not None and wcur != qcur:
        mismatch += 1
    ksm = float(r['الخصم']) if pd.notna(r['الخصم']) and isinstance(r['الخصم'],(int,float)) else 0.0
    invoices.append({'التاريخ': d, 'رقم': r['رقم_الفاتورة'], 'العميل': cust,
                     'العملة': cur, 'القيمة': q if q is not None else 0.0,
                     'الواصل': w if w is not None else 0.0, 'الخصم': ksm,
                     'النوع': str(r['النوع']).strip() if pd.notna(r['النوع']) else ''})
print('valid invoices:', len(invoices), '| blank template rows skipped:', skip2, '| mixed-currency rows:', mismatch)
inv_df = pd.DataFrame(invoices)
print('invoice totals by currency:'); print(inv_df.groupby('العملة')[['القيمة','الواصل','الخصم']].sum())

# verify identity: متبقي = قيمة - واصل - خصم (only for rows where متبقي columns filled)
inv_chk = inv_num.copy()
for c in ['متبقي_ي','متبقي_س','متبقي_د','قيمة_ي','قيمة_س','قيمة_د','واصل_ي','واصل_س','واصل_د']:
    inv_chk[c] = pd.to_numeric(inv_chk[c], errors='coerce')
inv_chk['الخصم'] = pd.to_numeric(inv_chk['الخصم'], errors='coerce').fillna(0)
chk = inv_chk[(inv_chk[['قيمة_ي','قيمة_س','قيمة_د']].notna().any(axis=1))]
rem = chk['متبقي_ي'].fillna(0)+chk['متبقي_س'].fillna(0)+chk['متبقي_د'].fillna(0)
calc = chk['قيمة_ي'].fillna(0)+chk['قيمة_س'].fillna(0)+chk['قيمة_د'].fillna(0)-chk['واصل_ي'].fillna(0)-chk['واصل_س'].fillna(0)-chk['واصل_د'].fillna(0)-chk['الخصم']
diff = (rem - calc).abs()
print('identity remaining = invoice - paid - discount: rows checked', len(chk), '| mismatches >1:', int((diff>1).sum()), '| max diff:', diff.max())

# dates range
print('receipts date range:', rec_df['التاريخ'].min(), '->', rec_df['التاريخ'].max())
print('invoices date range:', inv_df['التاريخ'].min(), '->', inv_df['التاريخ'].max())

rec_df.to_pickle('/home/user/rec_df.pkl')
inv_df.to_pickle('/home/user/inv_df.pkl')
print('OK')
