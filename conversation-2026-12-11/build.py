# -*- coding: utf-8 -*-
import pandas as pd, numpy as np, re
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

SRC = '/home/user/sanadat.xls'
CONV = '/home/user/conv/sanadat.xlsx'
OUT = '/home/user/السندات_مع_دفتر_اليومية.xlsx'
CUR = {'يمني': 'ريال يمني', 'سعودي': 'ريال سعودي', 'دولار': 'دولار أمريكي'}

def fix_date(v):
    if isinstance(v, str):
        s = v.strip()
        if s == '09/07/20020':
            return pd.Timestamp('2020-07-09')
        return pd.NaT
    return pd.to_datetime(v, errors='coerce')

# ---------------- receipts ----------------
rec = pd.read_excel(SRC, sheet_name='اسناد قبض 1', engine='calamine', header=None)
rec.columns = ['م','يمني','سعودي','دولار','رقم_السند','التاريخ','العميل','العنوان','نوع_الاستلام','التحويل','رقم_الحوالة','المستلم','ملاحظة']
rec = rec.iloc[1:]
rn = rec[pd.to_numeric(rec['رقم_السند'], errors='coerce').notna()].copy()

rows = []  # (date, type, no, desc, customer, currency, debit, credit)
def amt(v):
    return float(v) if isinstance(v, (int, float, np.integer, np.floating)) and not pd.isna(v) else 0.0

for _, r in rn.iterrows():
    d = fix_date(r['التاريخ'])
    cust = str(r['العميل']).strip() if pd.notna(r['العميل']) else ''
    no = float(r['رقم_السند'])
    bio = 'سند قبض رقم %g' % no
    ns = str(r['نوع_الاستلام']).strip() if pd.notna(r['نوع_الاستلام']) else ''
    tr = str(r['التحويل']).strip() if pd.notna(r['التحويل']) else ''
    if ns: bio += ' - ' + ns
    if tr: bio += ' عبر ' + tr
    for c in ['يمني', 'سعودي', 'دولار']:
        a = amt(r[c])
        if a != 0:
            rows.append((d, 'سند قبض', no, bio, cust, CUR[c], 0.0, a))

n_receipts = sum(1 for x in rows if x[1] == 'سند قبض')

# ---------------- invoices ----------------
inv = pd.read_excel(SRC, sheet_name='فواتير مبيعات', engine='calamine', header=None)
inv.columns = ['الدفتر','متبقي_ي','متبقي_س','متبقي_د','واصل_ي','واصل_س','واصل_د','قيمة_ي','قيمة_س','قيمة_د','العميل','رقم_الفاتورة','النوع','التاريخ','الخصم','X15','ملاحظة'][:17]
i = inv[pd.to_numeric(inv['رقم_الفاتورة'], errors='coerce').notna()].copy()
for c in ['متبقي_ي','متبقي_س','متبقي_د','واصل_ي','واصل_س','واصل_د','قيمة_ي','قيمة_س','قيمة_د']:
    i[c] = pd.to_numeric(i[c], errors='coerce')
i['الخصم'] = pd.to_numeric(i['الخصم'], errors='coerce')

n_inv = n_paid = n_disc = 0
for _, r in i.iterrows():
    d = fix_date(r['التاريخ'])
    cust = str(r['العميل']).strip() if pd.notna(r['العميل']) else ''
    no = float(r['رقم_الفاتورة'])
    typ = str(r['النوع']).strip() if pd.notna(r['النوع']) else ''
    vals = {c: amt(r['قيمة_' + sfx]) for c, sfx in [('يمني','ي'),('سعودي','س'),('دولار','د')]}
    paid = {c: amt(r['واصل_' + sfx]) for c, sfx in [('يمني','ي'),('سعودي','س'),('دولار','د')]}
    disc = amt(r['الخصم'])
    if all(v == 0 for v in vals.values()) and all(v == 0 for v in paid.values()) and disc == 0:
        continue
    main_cur = None
    for c in ['يمني','سعودي','دولار']:
        if vals[c] != 0:
            main_cur = c
            n_inv += 1
            rows.append((d, 'فاتورة مبيعات', no, 'فاتورة رقم %g (%s) - %s' % (no, typ, cust), cust, CUR[c], vals[c], 0.0))
    for c in ['يمني','سعودي','دولار']:
        if paid[c] != 0:
            n_paid += 1
            rows.append((d, 'واصل على فاتورة', no, 'واصل على فاتورة رقم %g - %s' % (no, cust), cust, CUR[c], 0.0, paid[c]))
    if disc != 0:
        dc = main_cur if main_cur else next((c for c in ['يمني','سعودي','دولار'] if paid[c] != 0), 'يمني')
        n_disc += 1
        rows.append((d, 'خصم', no, 'خصم على فاتورة رقم %g - %s' % (no, cust), cust, CUR[dc], 0.0, disc))

led = pd.DataFrame(rows, columns=['التاريخ','النوع','الرقم','البيان','العميل','العملة','مدين','دائن'])
led = led.sort_values('التاريخ', na_position='first').reset_index(drop=True)

# expected totals for verification
exp = {}
for cur_ar in CUR.values():
    sub = led[led['العملة'] == cur_ar]
    exp[cur_ar] = (round(sub['مدين'].sum(), 2), round(sub['دائن'].sum(), 2))
src_inv = {CUR[l]: round(float(i['قيمة_' + s].fillna(0).sum()), 2) for l, s in [('يمني','ي'),('سعودي','س'),('دولار','د')]}
src_paid = {CUR[l]: round(float(i['واصل_' + s].fillna(0).sum()), 2) for l, s in [('يمني','ي'),('سعودي','س'),('دولار','د')]}
rec_tot = {CUR[c]: round(float(pd.to_numeric(rn[c], errors='coerce').fillna(0).sum()), 2) for c in ['يمني','سعودي','دولار']}

print('ledger rows:', len(led), '| receipts:', n_receipts, '| invoice rows:', n_inv, '| paid rows:', n_paid, '| discount rows:', n_disc)
print('date range:', led['التاريخ'].min(), '->', led['التاريخ'].max())

# ---------------- write workbook ----------------
wb = load_workbook(CONV)
if 'دفتر اليومية' in wb.sheetnames:
    del wb['دفتر اليومية']
if 'كشف حساب' in wb.sheetnames:
    del wb['كشف حساب']
ws = wb.create_sheet('دفتر اليومية')

hdr = ['التاريخ','النوع','الرقم','البيان','العميل','العملة','مدين','دائن','مساعد']
hfill = PatternFill('solid', fgColor='1F4E79')
hfont = Font(bold=True, color='FFFFFF', size=12)
thin = Side(style='thin', color='BFBFBF')
border = Border(left=thin, right=thin, top=thin, bottom=thin)
for j, h in enumerate(hdr, start=1):
    c = ws.cell(1, j, h)
    c.fill = hfill; c.font = hfont; c.alignment = Alignment(horizontal='center', vertical='center')

r = 2
for t, typ, no, desc, cust, cur, deb, cred in led.itertuples(index=False):
    ws.cell(r, 1, t.to_pydatetime() if pd.notna(t) else None).number_format = 'yyyy-mm-dd'
    ws.cell(r, 2, typ)
    ws.cell(r, 3, int(no) if float(no).is_integer() else no)
    ws.cell(r, 4, desc)
    ws.cell(r, 5, cust)
    ws.cell(r, 6, cur)
    ws.cell(r, 7, deb).number_format = '#,##0.00'
    ws.cell(r, 8, cred).number_format = '#,##0.00'
    ws.cell(r, 9, '=IF(AND($F{r}=\'كشف حساب\'!$C$3,$A{r}>=\'كشف حساب\'!$C$4,$A{r}<=\'كشف حساب\'!$C$5,($G{r}+$H{r})>0),IF(ISNUMBER($I{p}),$I{p},0)+1,"")'.format(r=r, p=r-1))
    r += 1
n_led = r - 1
ws.column_dimensions['A'].width = 12; ws.column_dimensions['B'].width = 15
ws.column_dimensions['C'].width = 8; ws.column_dimensions['D'].width = 42
ws.column_dimensions['E'].width = 28; ws.column_dimensions['F'].width = 12
ws.column_dimensions['G'].width = 14; ws.column_dimensions['H'].width = 14
ws.column_dimensions['I'].hidden = True
ws.sheet_view.rightToLeft = True
ws.freeze_panes = 'A2'
ws.auto_filter.ref = 'A1:H%d' % n_led

# ---------------- statement sheet ----------------
ks = wb.create_sheet('كشف حساب', 0)  # put first? index 0 -> before others
ks.sheet_view.rightToLeft = True
tfill = PatternFill('solid', fgColor='1F4E79')
ifill = PatternFill('solid', fgColor='FFF2CC')
bold = Font(bold=True, size=12)
ks['B1'] = 'كشف حساب (دائن / مدين)'; ks['B1'].font = Font(bold=True, size=16, color='1F4E79')
ks['B3'] = 'العملة'; ks['C3'] = 'ريال يمني'; ks['C3'].fill = ifill; ks['C3'].font = bold
ks['B4'] = 'من تاريخ'; ks['C4'] = pd.Timestamp('2018-01-01').to_pydatetime(); ks['C4'].number_format = 'yyyy-mm-dd'; ks['C4'].fill = ifill; ks['C4'].font = bold
ks['B5'] = 'إلى تاريخ'; ks['C5'] = pd.Timestamp('2026-12-31').to_pydatetime(); ks['C5'].number_format = 'yyyy-mm-dd'; ks['C5'].fill = ifill; ks['C5'].font = bold
dv = DataValidation(type='list', formula1='"ريال يمني,ريال سعودي,دولار أمريكي"', allow_blank=False)
ks.add_data_validation(dv); dv.add(ks['C3'])

L = "'دفتر اليومية'"
ks['B7'] = 'الرصيد الافتتاري (مدين - دائن قبل تاريخ البداية)'
ks['C7'] = '=SUMIFS({L}!$G$2:$G${n},{L}!$F$2:$F${n},$C$3,{L}!$A$2:$A${n},"<"&$C$4)-SUMIFS({L}!$H$2:$H${n},{L}!$F$2:$F${n},$C$3,{L}!$A$2:$A${n},"<"&$C$4)'.format(L=L, n=n_led)
ks['C7'].number_format = '#,##0.00'; ks['C7'].font = bold

for j, h in enumerate(['التاريخ','النوع','الرقم','البيان','العملة','مدين','دائن'], start=2):
    c = ks.cell(9, j, h); c.fill = hfill; c.font = hfont; c.alignment = Alignment(horizontal='center')
NMOV = 500
first, last = 10, 10 + NMOV - 1
for k in range(1, NMOV + 1):
    rr = 9 + k
    m = 'MATCH(%d,%s!$I$2:$I$%d,0)' % (k, L, n_led)
    for col, src in zip('BCDEFG', 'ABCDFG'):
        ks['%s%d' % (col, rr)] = '=IFERROR(INDEX({L}!${s}:${s},{m}),"")'.format(L=L, s=src, m=m)
    ks['B%d' % rr].number_format = 'yyyy-mm-dd'
    ks['F%d' % rr].number_format = '#,##0.00'
    ks['G%d' % rr].number_format = '#,##0.00'
tr = last + 2
ks['B%d' % tr] = 'الإجمالي خلال الفترة'; ks['B%d' % tr].font = bold
ks['F%d' % tr] = '=SUMIFS({L}!$G$2:$G${n},{L}!$F$2:$F${n},$C$3,{L}!$A$2:$A${n},">="&$C$4,{L}!$A$2:$A${n},"<="&$C$5)'.format(L=L, n=n_led)
ks['G%d' % tr] = '=SUMIFS({L}!$H$2:$H${n},{L}!$F$2:$F${n},$C$3,{L}!$A$2:$A${n},">="&$C$4,{L}!$A$2:$A${n},"<="&$C$5)'.format(L=L, n=n_led)
for cc in 'FG':
    ks['%s%d' % (cc, tr)].number_format = '#,##0.00'; ks['%s%d' % (cc, tr)].font = bold
    ks['%s%d' % (cc, tr)].fill = tfill; ks['%s%d' % (cc, tr)].font = Font(bold=True, color='FFFFFF')
ks['B%d' % (tr+1)] = 'عدد الحركات المعروضة'; ks['B%d' % (tr+1)].font = bold
ks['C%d' % (tr+1)] = '=MAX({L}!$I$2:$I${n})'.format(L=L, n=n_led)
ks['B%d' % (tr+2)] = 'الرصيد الختامي'; ks['B%d' % (tr+2)].font = Font(bold=True, size=13)
ks['C%d' % (tr+2)] = '=$C$7+F{tr}-G{tr}'.format(tr=tr)
ks['C%d' % (tr+2)].number_format = '#,##0.00'; ks['C%d' % (tr+2)].font = Font(bold=True, size=13, color='C00000')
ks['B%d' % (tr+4)] = 'ملاحظة: الرصيد الختامي = الرصيد الافتتاري + مجموع المدين (الفواتير) - مجموع الدائن (الواصلات وسندات القبض والخصم)'
for col, w in zip('ABCDEFG', [3, 13, 16, 9, 46, 13, 14, 14]):
    ks.column_dimensions[col].width = w
ks.freeze_panes = 'A10'

wb.save(OUT)
print('saved', OUT, '| ledger rows:', n_led)

# expected check data
import json
json.dump({'exp': exp, 'src_inv': src_inv, 'src_paid': src_paid, 'rec_tot': rec_tot},
          open('/home/user/expected.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps({'exp': exp, 'src_inv': src_inv, 'src_paid': src_paid, 'rec_tot': rec_tot}, ensure_ascii=False, indent=1))
