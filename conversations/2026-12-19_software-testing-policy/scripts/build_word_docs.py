# -*- coding: utf-8 -*-
import re, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
_ROOT = _os.path.dirname(_HERE)                      # .../2026-12-19_software-testing-policy
SRC = _os.path.join(_ROOT, "sources", "pasted-text-1797670968073.txt")
OUT = _os.path.join(_ROOT, "outputs")
_os.makedirs(OUT, exist_ok=True)

FONT_AR = "Simplified Arabic"
FONT_LAT = "Calibri"
FONT_MONO = "Consolas"

NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x54, 0x96)
DARK = RGBColor(0x1A, 0x1A, 0x1A)
GREY = RGBColor(0x59, 0x59, 0x59)

RPR_ORDER = ['rStyle','rFonts','b','bCs','i','iCs','caps','smallCaps','strike','dstrike',
             'outline','shadow','emboss','imprint','noProof','snapToGrid','vanish','webHidden',
             'color','spacing','w','kern','position','sz','szCs','highlight','u','effect','bdr',
             'shd','fitText','vertAlign','rtl','cs','em','lang','eastAsianLayout','specVanish','oMath']
PPR_ORDER = ['pStyle','keepNext','keepLines','pageBreakBefore','framePr','widowControl','numPr',
             'suppressLineNumbers','pBdr','shd','tabs','suppressAutoHyphens','kinsoku','wordWrap',
             'overflowPunct','topLinePunct','autoSpaceDE','autoSpaceDN','bidi','adjustRightInd',
             'snapToGrid','spacing','ind','contextualSpacing','mirrorIndents','suppressOverlap','jc',
             'textDirection','textAlignment','textboxTightWrap','outlineLvl','divId','cnfStyle','rPr',
             'sectPr','pPrChange']
TBLPR_ORDER = ['tblStyle','tblpPr','tblOverlap','bidiVisual','tblStyleRowBandSize','tblStyleColBandSize',
               'tblW','jc','tblCellSpacing','tblInd','tblBorders','shd','tblLayout','tblCellMar','tblLook',
               'tblCaption','tblDescription']

def ordered_insert(parent, el, order):
    tag = el.tag.split('}')[-1]
    idx = order.index(tag) if tag in order else len(order) - 1
    for child in parent:
        ctag = child.tag.split('}')[-1]
        cidx = order.index(ctag) if ctag in order else len(order) - 1
        if cidx > idx:
            child.addprevious(el)
            return el
    parent.append(el)
    return el

def ensure(parent, tag, order):
    existing = parent.find(qn('w:' + tag))
    if existing is not None:
        return existing
    el = OxmlElement('w:' + tag)
    ordered_insert(parent, el, order)
    return el

def has_arabic(s):
    return any('\u0600' <= ch <= '\u06FF' or '\u0750' <= ch <= '\u077F' for ch in s)

def set_run(r, size, bold=False, italic=False, color=None, mono=False):
    latin = FONT_MONO if mono else FONT_LAT
    r.font.name = latin
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    if color is not None:
        r.font.color.rgb = color
    rPr = r._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); ordered_insert(rPr, rFonts, RPR_ORDER)
    rFonts.set(qn('w:ascii'), latin)
    rFonts.set(qn('w:hAnsi'), latin)
    rFonts.set(qn('w:cs'), FONT_AR)
    rFonts.set(qn('w:eastAsia'), latin)
    szCs = OxmlElement('w:szCs'); szCs.set(qn('w:val'), str(int(round(size * 2))))
    ordered_insert(rPr, szCs, RPR_ORDER)
    if bold:
        bCs = OxmlElement('w:bCs'); ordered_insert(rPr, bCs, RPR_ORDER)
    if italic:
        iCs = OxmlElement('w:iCs'); ordered_insert(rPr, iCs, RPR_ORDER)
    rtl = OxmlElement('w:rtl'); ordered_insert(rPr, rtl, RPR_ORDER); rtl.set(qn('w:val'), '1')
    return r

def rtl_par(p):
    pPr = p._p.get_or_add_pPr()
    ensure(pPr, 'bidi', PPR_ORDER)
    return p

def add_border(p, color='1F3864', sz=12, space=6, side='bottom'):
    pPr = p._p.get_or_add_pPr()
    pBdr = ensure(pPr, 'pBdr', PPR_ORDER)
    b = OxmlElement('w:' + side)
    b.set(qn('w:val'), 'single'); b.set(qn('w:sz'), str(sz))
    b.set(qn('w:space'), str(space)); b.set(qn('w:color'), color)
    pBdr.append(b)

def add_runs(p, text, size, bold=False, italic=False, color=None):
    text = text.replace('`', '')
    parts = re.split(r'(\*\*)', text)
    b = bold
    for part in parts:
        if part == '**':
            b = not b
            continue
        if part == '':
            continue
        segs = re.split(r'([A-Za-z0-9 .,:/_\-\{\}\(\)\+#]+)', part)
        for seg in segs:
            if seg == '':
                continue
            r = p.add_run(seg)
            set_run(r, size, bold=b, italic=italic, color=color, mono=not has_arabic(seg) and
                    bool(re.fullmatch(r'[A-Za-z0-9 .,:/_\-\{\}\(\)\+#]+', seg)) and False)
    return p

def clean(s):
    s = re.sub(r'\s*\[cite:[^\]]*\]', '', s)
    s = s.replace('\u200f', '')
    return s.strip()

# ---------------- table helpers ----------------

def set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)

def set_table_borders(table, color='B7C3D6'):
    tblPr = table._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), '6')
        el.set(qn('w:space'), '0'); el.set(qn('w:color'), color)
        borders.append(el)
    ordered_insert(tblPr, borders, TBLPR_ORDER)

def set_table_cell_margins(table, left=90, right=90, top=50, bottom=50):
    tblPr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for k, v in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        el = OxmlElement('w:' + k)
        el.set(qn('w:w'), str(v)); el.set(qn('w:type'), 'dxa')
        mar.append(el)
    ordered_insert(tblPr, mar, TBLPR_ORDER)

def build_table(doc, rows, avail_width, base_size=None):
    ncols = len(rows[0])
    if base_size is None:
        base_size = 7.5 if ncols >= 10 else (8.5 if ncols >= 6 else 9)
    table = doc.add_table(rows=0, cols=ncols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = table._tbl.tblPr
    ensure(tblPr, 'bidiVisual', TBLPR_ORDER)
    tblW = OxmlElement('w:tblW'); tblW.set(qn('w:w'), '5000'); tblW.set(qn('w:type'), 'pct')
    ordered_insert(tblPr, tblW, TBLPR_ORDER)
    layout = OxmlElement('w:tblLayout'); layout.set(qn('w:type'), 'fixed')
    ordered_insert(tblPr, layout, TBLPR_ORDER)
    set_table_borders(table)
    set_table_cell_margins(table)

    # column weights
    weights = []
    for ci in range(ncols):
        lens = []
        for row in rows:
            if ci < len(row):
                lens.append(len(re.sub(r'[*`]', '', row[ci])) + 3)
        avg = sum(lens) / max(len(lens), 1)
        weights.append(max(6.0, min(avg, 55.0)) ** 0.85)
    total = sum(weights)
    table.autofit = False

    for ri, row in enumerate(rows):
        cells = table.add_row().cells
        is_header = (ri == 0)
        for ci in range(ncols):
            text = row[ci] if ci < len(row) else ''
            cell = cells[ci]
            cell.width = Emu(int(avail_width * weights[ci] / total))
            cell.vertical_alignment = 1  # center
            chunks = [c for c in re.split(r'<br\s*/?>', text)]
            cell.paragraphs[0].text = ''
            first = True
            for chunk in chunks:
                p = cell.paragraphs[0] if first else cell.add_paragraph()
                first = False
                rtl_par(p)
                pf = p.paragraph_format
                pf.space_before = Pt(1.5); pf.space_after = Pt(1.5)
                pf.line_spacing = 1.05
                if is_header:
                    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
                add_runs(p, chunk, base_size, bold=is_header, color=RGBColor(0xFF, 0xFF, 0xFF) if is_header else DARK)
            if is_header:
                set_cell_bg(cell, '1F3864')
            elif ri % 2 == 0:
                set_cell_bg(cell, 'F1F5FB')
        # repeat header row
        if is_header:
            trPr = table.rows[0]._tr.get_or_add_trPr()
            th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true')
            trPr.append(th)
    return table

# ---------------- document skeleton ----------------

def new_document():
    doc = Document()
    st = doc.styles['Normal']
    st.font.name = FONT_LAT
    st.font.size = Pt(11)
    rPr = st.element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts'); ordered_insert(rPr, rFonts, RPR_ORDER)
    rFonts.set(qn('w:ascii'), FONT_LAT); rFonts.set(qn('w:hAnsi'), FONT_LAT)
    rFonts.set(qn('w:cs'), FONT_AR)
    szCs = OxmlElement('w:szCs'); szCs.set(qn('w:val'), '22')
    ordered_insert(rPr, szCs, RPR_ORDER)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.9)
    sec.top_margin = Cm(1.8); sec.bottom_margin = Cm(1.6)
    sec.header_distance = Cm(1.0); sec.footer_distance = Cm(0.9)
    sectPr = sec._sectPr
    if sectPr.find(qn('w:bidi')) is None:
        bidi = OxmlElement('w:bidi')
        sectPr.insert(0, bidi)
    return doc

def add_field(paragraph, instr, size=9, color=GREY):
    r = paragraph.add_run()
    set_run(r, size, color=color)
    f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' %s ' % instr
    f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'separate')
    t = OxmlElement('w:t'); t.text = '1'
    f3 = OxmlElement('w:fldChar'); f3.set(qn('w:fldCharType'), 'end')
    r._r.append(f1); r._r.append(it); r._r.append(f2); r._r.append(t); r._r.append(f3)

def setup_header_footer(doc, header_text):
    sec = doc.sections[0]
    hp = sec.header.paragraphs[0]
    rtl_par(hp)
    hp.paragraph_format.space_after = Pt(2)
    r = hp.add_run(header_text)
    set_run(r, 8.5, color=GREY)
    add_border(hp, color='B7C3D6', sz=6, space=2, side='bottom')

    fp = sec.footer.paragraphs[0]
    rtl_par(fp)
    fp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run('صفحة ')
    set_run(r, 9, color=GREY)
    add_field(fp, 'PAGE')
    r = fp.add_run(' من ')
    set_run(r, 9, color=GREY)
    add_field(fp, 'NUMPAGES')

# ---------------- markdown-ish converter ----------------

def convert(doc, lines, header_text):
    setup_header_footer(doc, header_text)
    i = 0
    n = len(lines)
    landscape = False
    while i < n:
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()

        if stripped == '' or stripped == '---' or stripped == '***':
            i += 1
            continue

        # table block
        if stripped.startswith('|'):
            block = []
            while i < n and lines[i].strip().startswith('|'):
                block.append(lines[i].strip())
                i += 1
            rows = []
            for bl in block:
                cells = [clean(c) for c in bl.strip('|').split('|')]
                if all(re.fullmatch(r':?-{2,}:?', c.strip() or '-') for c in cells):
                    continue
                rows.append([c.replace('*(', '').replace(')*', '') for c in cells])
            if not rows:
                continue
            ncols = len(rows[0])
            if ncols >= 12 and not landscape:
                sec = doc.add_section(WD_SECTION.NEW_PAGE)
                sec.orientation = WD_ORIENT.LANDSCAPE
                sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
                sec.left_margin = sec.right_margin = Cm(1.5)
                sec.top_margin = Cm(1.5); sec.bottom_margin = Cm(1.3)
                landscape = True
            avail = doc.sections[-1].page_width - doc.sections[-1].left_margin - doc.sections[-1].right_margin
            build_table(doc, rows, avail)
            if landscape:
                sec = doc.add_section(WD_SECTION.NEW_PAGE)
                sec.orientation = WD_ORIENT.PORTRAIT
                sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
                sec.left_margin = sec.right_margin = Cm(1.9)
                sec.top_margin = Cm(1.8); sec.bottom_margin = Cm(1.6)
                landscape = False
            # spacer
            p = doc.add_paragraph(); rtl_par(p)
            p.paragraph_format.space_after = Pt(2)
            continue

        # headings
        if stripped.startswith('# '):
            txt = clean(stripped[2:])
            p = doc.add_paragraph(); rtl_par(p)
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_runs(p, txt, 22, bold=True, color=NAVY)
            i += 1
            continue
        if stripped.startswith('## '):
            txt = clean(stripped[3:])
            p = doc.add_paragraph(); rtl_par(p)
            p.paragraph_format.space_before = Pt(16); p.paragraph_format.space_after = Pt(7)
            p.paragraph_format.keep_with_next = True
            add_runs(p, txt, 15, bold=True, color=NAVY)
            add_border(p, color='1F3864', sz=8, space=4, side='bottom')
            i += 1
            continue
        if stripped.startswith('### '):
            txt = clean(stripped[4:])
            p = doc.add_paragraph(); rtl_par(p)
            p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.keep_with_next = True
            add_runs(p, txt, 12.5, bold=True, color=BLUE)
            i += 1
            continue

        # italic subtitle / note  *( ... )*
        m = re.fullmatch(r'\*\((.*)\)\*', stripped)
        if m:
            txt = clean(m.group(1)).replace('`', '').replace('ملاحظة *:', 'ملاحظة (*):')
            p = doc.add_paragraph(); rtl_par(p)
            centered = len(txt) < 120 and ('Policy' in txt or 'Strategy' in txt or 'Development' in txt)
            if centered:
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(14)
                add_runs(p, txt, 11.5, italic=True, color=GREY)
            else:
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(8)
                p.paragraph_format.line_spacing = 1.15
                add_runs(p, txt, 9, italic=True, color=GREY)
            i += 1
            continue

        # lists
        mlist = re.match(r'^(\s*)([*\-]\s+|\d+\.\s+)(.*)$', line)
        if mlist:
            indent, marker, content = mlist.group(1), mlist.group(2), mlist.group(3)
            level = len(indent) // 2
            txt = clean(content)
            p = doc.add_paragraph(); rtl_par(p)
            pf = p.paragraph_format
            pf.left_indent = Cm(0.6 + 0.6 * level)
            pf.first_line_indent = Cm(-0.55)
            pf.space_before = Pt(1); pf.space_after = Pt(5)
            pf.line_spacing = 1.12
            bullet = '•' if marker.strip().endswith(('*', '-')) else marker.strip()
            if bullet != '•':
                add_runs(p, bullet + ' ', 11, bold=False, color=NAVY)
            else:
                add_runs(p, '• ', 11, color=NAVY)
            add_runs(p, txt, 11)
            i += 1
            continue

        # normal paragraph
        txt = clean(stripped)
        p = doc.add_paragraph(); rtl_par(p)
        p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(7)
        p.paragraph_format.line_spacing = 1.18
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_runs(p, txt, 11)
        i += 1

# ---------------- main ----------------

with open(SRC, encoding='utf-8') as f:
    all_lines = f.read().replace('\r\n', '\n').split('\n')

idx1 = next(k for k, l in enumerate(all_lines) if l.startswith('# الوثيقة الأولى'))
idx2 = next(k for k, l in enumerate(all_lines) if l.startswith('# الوثيقة الثانية'))
idx_end = next(k for k, l in enumerate(all_lines) if l.startswith('**ملاحظة عملية'))

doc1_lines = all_lines[idx1 + 1:idx2]
doc2_lines = all_lines[idx2 + 1:idx_end]

cfg = [
    (doc1_lines, 'STP-001_Software_Testing_Policy_v2.0.docx',
     'سياسة اختبار البرمجيات وضمان الجودة — STP-001 الإصدار 2.0'),
    (doc2_lines, 'STP-001-STR-001_Organizational_Test_Strategy_v1.0.docx',
     'استراتيجية الاختبار التنظيمية لإدارة التطوير — STP-001-STR-001 الإصدار 1.0'),
]

for lines, fname, header in cfg:
    doc = new_document()
    convert(doc, lines, header)
    path = os.path.join(OUT, fname)
    doc.save(path)
    print('saved', path)
