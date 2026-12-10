"""Minimal, dependency-light DOCX writer for the manuscript (python-docx).
Inline markup: **bold**, *italic*, ^superscript^, ~subscript~. Citations are written as [@key] and resolved to
numbered Vancouver-style references in order of first appearance."""
import re
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, Inches

TOKEN = re.compile(r"(`[^`]+`|\*\*.+?\*\*|\*.+?\*|\^.+?\^|~.+?~)")


class Doc:
    def __init__(self, font="Times New Roman", size=11, line_numbers=True, spacing=1.5):
        self.d = Document()
        st = self.d.styles["Normal"]; st.font.name = font; st.font.size = Pt(size)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), font)
        st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = spacing
        for name, sz in (("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 11)):
            h = self.d.styles[name]; h.font.name = font; h.font.size = Pt(sz); h.font.bold = True; h.font.color.rgb = None
            h.element.rPr.rFonts.set(qn("w:eastAsia"), font)
        s = self.d.sections[0]; s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"): setattr(s, m, Cm(2.5))
        if line_numbers:
            ln = OxmlElement("w:lnNumType"); ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous"); s._sectPr.append(ln)
        self._page_numbers(s)
        self.refs, self.cite_order = {}, []
        self.fig_n = 0; self.tab_n = 0

    def _page_numbers(self, section):
        p = section.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run()
        for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            if t:
                e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
            else:
                e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; r._r.append(e)

    # ---------------------------------------------------------------- inline text
    def _runs(self, p, text, size=None, bold=None):
        for part in TOKEN.split(text):
            if not part: continue
            if part.startswith("`") and part.endswith("`") and len(part) > 2: r = p.add_run(part[1:-1]); r.font.name = "Courier New"
            elif part.startswith("**") and part.endswith("**"): r = p.add_run(part[2:-2]); r.bold = True
            elif part.startswith("*") and part.endswith("*") and len(part) > 2: r = p.add_run(part[1:-1]); r.italic = True
            elif part.startswith("^") and part.endswith("^"): r = p.add_run(part[1:-1]); r.font.superscript = True
            elif part.startswith("~") and part.endswith("~"): r = p.add_run(part[1:-1]); r.font.subscript = True
            else: r = p.add_run(part)
            if size: r.font.size = Pt(size)
            if bold: r.bold = True

    def cite(self, text):
        """Replace [@a; @b] with numbered [1, 2] in order of first appearance."""
        def rep(m):
            keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
            nums = []
            for k in keys:
                if k not in self.cite_order: self.cite_order.append(k)
                nums.append(self.cite_order.index(k) + 1)
            nums = sorted(set(nums)); out, i = [], 0
            while i < len(nums):                          # compress runs 1,2,3 -> 1-3
                j = i
                while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1: j += 1
                out.append(f"{nums[i]}" if j == i else (f"{nums[i]}, {nums[j]}" if j == i + 1 else f"{nums[i]}-{nums[j]}")); i = j + 1
            return "[" + ", ".join(out) + "]"
        return re.sub(r"\[(@[^\]]+)\]", rep, text)

    def h(self, text, level=1): self.d.add_heading(text, level=level)

    def p(self, text, align=None, size=None, bold=None, italic=False, keep=False):
        para = self.d.add_paragraph(); self._runs(para, self.cite(text), size, bold)
        if italic:
            for r in para.runs: r.italic = True
        if align == "center": para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if keep: para.paragraph_format.keep_with_next = True
        return para

    def bullets(self, items):
        for it in items:
            para = self.d.add_paragraph(style="List Bullet"); self._runs(para, self.cite(it))

    def numbered(self, items):
        for it in items:
            para = self.d.add_paragraph(style="List Number"); self._runs(para, self.cite(it))

    def page_break(self): self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ---------------------------------------------------------------- figures and tables
    def figure(self, path, caption, width_cm=16.0, label=None):
        self.fig_n += 1; label = label or str(self.fig_n)
        self.d.add_picture(path, width=Cm(width_cm)); self.d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c = self.d.add_paragraph(); self._runs(c, f"**Fig. {label}** " + self.cite(caption), size=9.5); c.paragraph_format.line_spacing = 1.0
        return label

    def table(self, df, caption, font_size=8, col_widths=None, note=None, landscape=False, label=None):
        self.tab_n += 1; label = label or str(self.tab_n)
        cap = self.d.add_paragraph(); self._runs(cap, f"**Table {label}** " + self.cite(caption), size=9.5); cap.paragraph_format.keep_with_next = True; cap.paragraph_format.line_spacing = 1.0
        t = self.d.add_table(rows=1, cols=len(df.columns)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, c in enumerate(df.columns):
            cell = t.rows[0].cells[i]; cell.text = ""; para = cell.paragraphs[0]; self._runs(para, str(c), size=font_size, bold=True)
            para.paragraph_format.line_spacing = 1.0; para.paragraph_format.space_after = Pt(0)
            tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), "E8EEF7"); tcPr.append(shd)
        for _, row in df.iterrows():
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ""; para = cells[i].paragraphs[0]; self._runs(para, "" if v is None else str(v), size=font_size)
                para.paragraph_format.line_spacing = 1.0; para.paragraph_format.space_after = Pt(0)
        if col_widths:
            for row in t.rows:
                for i, w in enumerate(col_widths): row.cells[i].width = Cm(w)
        if note:
            n = self.d.add_paragraph(); self._runs(n, note, size=8.5); n.paragraph_format.line_spacing = 1.0
        else:
            self.d.add_paragraph().paragraph_format.space_after = Pt(2)
        return label

    def references(self, ref_text):
        self.h("References", 1)
        for i, k in enumerate(self.cite_order, 1):
            para = self.d.add_paragraph(); self._runs(para, f"{i}. {ref_text[k]}", size=10); para.paragraph_format.line_spacing = 1.0
            para.paragraph_format.left_indent = Cm(0.8); para.paragraph_format.first_line_indent = Cm(-0.8)

    def save(self, path): self.d.save(path)
