# -*- coding: utf-8 -*-
"""قالب سيناريوهات العرض — ملف وورد RTL عربي"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = "Arial"
NAVY = "1F4E79"
LIGHT = "DEEAF6"
EXAMPLE_FILL = "FFF2CC"

def set_rtl_para(p):
    pPr = p._p.get_or_add_pPr()
    bidi = OxmlElement('w:bidi'); bidi.set(qn('w:val'), '1')
    pPr.append(bidi)
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

def style_run(run, size=11, bold=False, color=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs'):
        rFonts.set(qn(attr), FONT)
    rtl = OxmlElement('w:rtl'); rtl.set(qn('w:val'), '1')
    rPr.append(rtl)

def rtl_table(table):
    tblPr = table._tbl.tblPr
    bidi = OxmlElement('w:bidiVisual')
    tblPr.append(bidi)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)

def fill_cell(cell, text, size=10.5, bold=False, fill=None, color=None):
    cell.text = ""
    p = cell.paragraphs[0]
    set_rtl_para(p)
    run = p.add_run(text)
    style_run(run, size=size, bold=bold, color=color)
    if fill:
        shade(cell, fill)

doc = Document()
for section in doc.sections:
    section.right_margin = Cm(1.8); section.left_margin = Cm(1.8)
    section.top_margin = Cm(1.8); section.bottom_margin = Cm(1.8)

# ================= الغلاف / بيانات المستند =================
title = doc.add_paragraph(); set_rtl_para(title)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
style_run(title.add_run("قالب سيناريوهات العرض\nعرض الأنظمة أمام مدير التطوير"), size=20, bold=True, color=NAVY)

sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
style_run(sub.add_run("يُعبّأ هذا القالب من كل مالك منتج — سيناريو أساسي إلزامي وسيناريو متقدم اختياري"), size=11, color="555555")

meta = doc.add_table(rows=5, cols=2)
meta.style = 'Table Grid'; meta.alignment = WD_TABLE_ALIGNMENT.CENTER
rtl_table(meta)
meta_rows = [
    ("النظام", ".........................."),
    ("مالك المنتج", ".........................."),
    ("تاريخ العرض", "2026/12/07"),
    ("الزمن الإجمالي المخصص", ".... دقائق"),
    ("حالة القالب", "مسودة / تمت المراجعة / معتمد"),
]
for i, (k, v) in enumerate(meta_rows):
    fill_cell(meta.rows[i].cells[0], k, bold=True, fill=LIGHT)
    fill_cell(meta.rows[i].cells[1], v)

doc.add_paragraph()

# ================= تعليمات التعبئة =================
h = doc.add_paragraph(); set_rtl_para(h)
style_run(h.add_run("تعليمات التعبئة"), size=14, bold=True, color=NAVY)
rules = [
    "السيناريو قصة كاملة تُروى على الشاشة، وليس جولة في شاشات النظام — كل سيناريو له هدف واحد يخرج به المدير.",
    "كل خطوة يجب أن يكون لها نتيجة متوقعة مرئية على الشاشة — أي خطوة بلا نتيجة تُحذف من العرض.",
    "بيانات العرض تُؤخذ من الحزمة الموحدة والمترابطة (نفس الأرقام والأسماء في كل الأنظمة).",
    "الزمن صارم: 2 إلى 3 دقائق للسيناريو الواحد — الخطوة 4 عمود الزمن إلزامي.",
    "خطة البديل إلزامية: رقم الصورة (Screenshot) أو الفيديو الاحتياطي لكل سيناريو.",
    "عمود (ملاحظة / معالجة) يُعبّأ أثناء العرض التجريبي الليلة — فيصبح القالب نفسه سجل المتابعة.",
]
for r in rules:
    p = doc.add_paragraph(); set_rtl_para(p)
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("• " + r), size=10.5)

doc.add_page_break()

# ================= جدول السيناريو =================
SCEN_HEADERS = ["رقم", "العنوان", "الهدف", "المتطلبات المسبقة", "الخطوات", "النتيجة المتوقعة", "المدة", "الملاحظات / المعالجة"]
SCEN_WIDTHS = [Cm(1.0), Cm(3.0), Cm(3.2), Cm(3.2), Cm(4.2), Cm(3.2), Cm(1.5), Cm(2.5)]

def scenario_table(title_text, steps_rows=None):
    t = doc.add_paragraph(); set_rtl_para(t)
    style_run(t.add_run(title_text), size=13, bold=True, color=NAVY)
    table = doc.add_table(rows=2, cols=8)
    table.style = 'Table Grid'; table.alignment = WD_TABLE_ALIGNMENT.CENTER
    rtl_table(table)
    for c, htxt in enumerate(SCEN_HEADERS):
        fill_cell(table.rows[0].cells[c], htxt, size=9.5, bold=True, fill=NAVY, color="FFFFFF")
    # row 1: filled example
    example = ["1", "اعتماد قيد يومية عبر الورك فلو",
               "الدورة الكاملة من إدخال القيد حتى اعتماده تعمل آلياً",
               "محاسب بصلاحية إدخال قيود + مسار اعتماد مفعل + بُعد مركز تكلفة موجود",
               "1) أدخل قيداً بمبلغ 25,000 على مركز تكلفة: فرع الرياض\n2) أرسل القيد للاعتماد\n3) سجّل دخول كمدير مالي واعتمد القيد",
               "رقم القيد QV-2026-0001 + الحالة: بانتظار الاعتماد ← ثم: تم الاعتماد + إشعار تلقائي للمحاسب",
               "3 د", ""]
    for c, v in enumerate(example):
        fill_cell(table.rows[1].cells[c], v, size=9, fill=EXAMPLE_FILL)
    # add blank scenario row
    row = table.add_row()
    for c in range(8):
        fill_cell(row.cells[c], "")
    # set widths
    for r_ in table.rows:
        for c, w in enumerate(SCEN_WIDTHS):
            r_.cells[c].width = w
    return table

# المثال المعبّأ + صف فارغ
scenario_table("السيناريو رقم 1 — (مثال معبّأ باللون الأصفر للاسترشاد + صف فارغ للتعبئة)")

doc.add_paragraph()
t2 = doc.add_paragraph(); set_rtl_para(t2)
style_run(t2.add_run("السيناريو رقم 2 — (أساسي / متقدم)"), size=13, bold=True, color=NAVY)
table2 = doc.add_table(rows=2, cols=8)
table2.style = 'Table Grid'; table2.alignment = WD_TABLE_ALIGNMENT.CENTER
rtl_table(table2)
for c, htxt in enumerate(SCEN_HEADERS):
    fill_cell(table2.rows[0].cells[c], htxt, size=9.5, bold=True, fill=NAVY, color="FFFFFF")
for r_i in range(1, 2):
    for c in range(8):
        fill_cell(table2.rows[r_i].cells[c], "")
row = table2.add_row()
for c in range(8):
    fill_cell(row.cells[c], "")
for r_ in table2.rows:
    for c, w in enumerate(SCEN_WIDTHS):
        r_.cells[c].width = w

doc.add_paragraph()
p_note = doc.add_paragraph(); set_rtl_para(p_note)
style_run(p_note.add_run("ملاحظة: انسخ جدول السيناريو بقدر ما تحتاج — سيناريو أساسي إلزامي لكل نظام، والمتقدم اختياري للأنظمة الجاهزة."), size=10, color="777777")

doc.add_page_break()

# ================= التوقيع والاعتماد =================
h2 = doc.add_paragraph(); set_rtl_para(h2)
style_run(h2.add_run("الاعتماد والتسليم"), size=14, bold=True, color=NAVY)
sign = doc.add_table(rows=4, cols=4)
sign.style = 'Table Grid'; sign.alignment = WD_TABLE_ALIGNMENT.CENTER
rtl_table(sign)
sheaders = ["البند", "الاسم", "التوقيع", "التاريخ"]
for c, htxt in enumerate(sheaders):
    fill_cell(sign.rows[0].cells[c], htxt, bold=True, fill=NAVY, color="FFFFFF")
srows = [
    ["إعداد السيناريو (مالك المنتج)", "", "", ""],
    ["مراجعة التنسيق (منسق العرض)", "", "", ""],
    ["اعتماد نهائي", "", "", ""],
]
for r_i, row_vals in enumerate(srows, start=1):
    for c, v in enumerate(row_vals):
        fill_cell(sign.rows[r_i].cells[c], v)

# checklist
doc.add_paragraph()
h3 = doc.add_paragraph(); set_rtl_para(h3)
style_run(h3.add_run("قائمة تحقق سريعة قبل التسليم"), size=12, bold=True, color=NAVY)
checks = [
    "كل خطوة لها نتيجة متوقعة مرئية",
    "بيانات العرض من الحزمة الموحدة والمترابطة",
    "الزمن محدد ولا يتجاوز 3 دقائق",
    "خطة بديل (Screenshot / فيديو) جاهزة",
    "قائمة الأعمدة والحقول (القالب الآخر) مكتملة لنفس الشاشات",
]
for chk in checks:
    p = doc.add_paragraph(); set_rtl_para(p)
    p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("☐  " + chk), size=10.5)

doc.save("/home/user/genspark/conversations/2026-12-06_system-demo-prep/outputs/قالب_سيناريوهات_العرض.docx")
print("saved")
