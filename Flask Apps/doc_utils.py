import re
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional

from docx import Document
from docx.shared import Inches, Pt, RGBColor as DocxRGB
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches as PptInches, Pt as PptPt
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _clean_math_delimiters(text: str) -> str:
    """Strip inline LaTeX wrappers and common TeX macros into clean plain text."""
    cleaned = re.sub(r"\$([^$\n]{1,60})\$", r"\1", text)
    cleaned = re.sub(r"\\text\{([^}]*)\}", r"\1", cleaned)
    replacements = {
        r"\times": "×",
        r"\cdot": "·",
        r"\lambda": "λ",
        r"\pi": "π",
        r"\theta": "θ",
        r"\mu": "μ",
        r"\phi": "φ",
        r"\omega": "ω",
        r"\Delta": "Δ",
        r"\AA": "Å",
        r"\degree": "°",
        r"\approx": "≈",
        r"\leq": "≤",
        r"\geq": "≥",
        r"\neq": "≠",
    }
    for tex, sym in replacements.items():
        cleaned = cleaned.replace(tex, sym)
    cleaned = re.sub(r"\^\{([^}]+)\}", r"^\1", cleaned)
    cleaned = re.sub(r"_\{([^}]+)\}", r"_\1", cleaned)
    return cleaned


def _add_formatted_runs(paragraph: Any, text: str) -> None:
    """Render **bold** and *italic* inline segments cleanly in python-docx."""
    cleaned = _clean_math_delimiters(text)
    parts = re.split(r"(\*\*.*?\*\*)", cleaned)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        else:
            paragraph.add_run(part)


def build_docx_from_text(
    title: str,
    sections: Optional[List[Dict[str, str]]] = None,
    body_text: Optional[str] = None,
    subtitle: Optional[str] = None,
) -> BytesIO:
    """Build a cleanly formatted, properly indented DOCX file in memory."""
    doc = Document()

    # Configure clean base Normal style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    title_heading = doc.add_heading(title, level=0)
    title_heading.paragraph_format.space_after = Pt(4)

    if subtitle:
        sub_p = doc.add_paragraph()
        sub_p.paragraph_format.space_after = Pt(12)
        run = sub_p.add_run(subtitle)
        run.italic = True
        run.font.color.rgb = DocxRGB(0x4B, 0x55, 0x63)

    def _append_markdown_lines(text: str) -> None:
        for raw_line in text.splitlines():
            leading_spaces = len(raw_line) - len(raw_line.lstrip(" "))
            line = raw_line.strip()
            if not line:
                continue

            # Skip Markdown horizontal rules (---, ***, ___)
            if re.fullmatch(r"[-*_]{3,}", line):
                continue

            if line.startswith("### "):
                h = doc.add_heading(line[4:].strip().replace("**", ""), level=3)
                h.paragraph_format.space_before = Pt(10)
                h.paragraph_format.space_after = Pt(4)
            elif line.startswith("## "):
                h = doc.add_heading(line[3:].strip().replace("**", ""), level=2)
                h.paragraph_format.space_before = Pt(12)
                h.paragraph_format.space_after = Pt(4)
            elif line.startswith("# "):
                h = doc.add_heading(line[2:].strip().replace("**", ""), level=1)
                h.paragraph_format.space_before = Pt(14)
                h.paragraph_format.space_after = Pt(6)
            elif re.match(r"^[-*•]\s+", line):
                content_txt = re.sub(r"^[-*•]\s+", "", line)
                p = doc.add_paragraph()
                indent = 0.5 if leading_spaces >= 2 else 0.28
                p.paragraph_format.left_indent = Inches(indent)
                p.paragraph_format.first_line_indent = Inches(-0.18)
                p.paragraph_format.space_after = Pt(3)
                p.add_run("• ")
                _add_formatted_runs(p, content_txt)
            elif re.match(r"^[A-Da-d][\)\.]\s+", line):
                # MCQ Option: indent cleanly beneath question
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.52)
                p.paragraph_format.first_line_indent = Inches(-0.22)
                p.paragraph_format.space_after = Pt(2)
                _add_formatted_runs(p, line)
            elif re.match(r"^(?:Answer|Correct Answer)\s*:", line, re.IGNORECASE):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.52)
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(10)
                label, rest = line.split(":", 1)
                lbl_run = p.add_run(label + ":")
                lbl_run.bold = True
                lbl_run.font.color.rgb = DocxRGB(0x1D, 0x4E, 0xD8)
                _add_formatted_runs(p, rest)
            elif re.match(r"^(?:Assertion\s*\(A\)|Reason\s*\(R\))\s*:", line, re.IGNORECASE):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.28)
                p.paragraph_format.space_after = Pt(3)
                label, rest = line.split(":", 1)
                lbl_run = p.add_run(label + ":")
                lbl_run.bold = True
                _add_formatted_runs(p, rest)
            elif re.match(r"^\d+[\.\)]\s+", line):
                # Numbered question or item with hanging indent
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.28)
                p.paragraph_format.first_line_indent = Inches(-0.28)
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(3)
                _add_formatted_runs(p, line)
            else:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(5)
                _add_formatted_runs(p, line)

    if sections:
        for sec in sections:
            if sec.get("heading"):
                h = doc.add_heading(sec["heading"], level=1)
                h.paragraph_format.space_before = Pt(12)
                h.paragraph_format.space_after = Pt(4)
            if sec.get("meta"):
                meta_p = doc.add_paragraph()
                meta_p.paragraph_format.space_after = Pt(6)
                r = meta_p.add_run(sec["meta"])
                r.italic = True
                r.font.color.rgb = DocxRGB(0x4B, 0x55, 0x63)
            if sec.get("content"):
                _append_markdown_lines(sec["content"])

    if body_text:
        _append_markdown_lines(body_text)

    if not sections and not body_text:
        title_heading.add_run("")

    stream = BytesIO()
    doc.save(stream)
    stream.seek(0)
    return stream


def _markdown_inline_to_rl(line: str) -> str:
    """Clean inline text, escape XML special chars, then apply ReportLab <b> and <i> tags."""
    cleaned = _clean_math_delimiters(line)
    escaped = cleaned.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<i>\1</i>", escaped)
    return escaped


def _build_rl_table(table_lines: List[str], cell_style: ParagraphStyle, header_style: ParagraphStyle, avail_width: float):
    """Convert Markdown table lines into a styled ReportLab Table with wrapped Paragraph cells."""
    rows = []
    for raw in table_lines:
        stripped = raw.strip().strip("|")
        cells = [c.strip() for c in stripped.split("|")]
        # Skip separator row like |---|---|
        if all(re.fullmatch(r"[:\-\s]+", c) or c == "" for c in cells):
            continue
        rows.append(cells)

    if not rows:
        return None

    col_count = max(len(r) for r in rows)
    normalized = [r + [""] * (col_count - len(r)) for r in rows]

    rl_data = []
    for r_idx, row in enumerate(normalized):
        st = header_style if r_idx == 0 else cell_style
        rl_data.append([Paragraph(_markdown_inline_to_rl(cell), st) for cell in row])

    # Give slightly wider space to middle/text columns when 3+ columns exist
    if col_count == 4:
        col_widths = [avail_width * 0.22, avail_width * 0.44, avail_width * 0.17, avail_width * 0.17]
    elif col_count == 3:
        col_widths = [avail_width * 0.28, avail_width * 0.50, avail_width * 0.22]
    else:
        col_widths = [avail_width / col_count] * col_count

    tbl = Table(rl_data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFF6FF")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
            ]
        )
    )
    return tbl


def build_pdf_from_markdown(title: str, content: str, subtitle: Optional[str] = None) -> BytesIO:
    """Build a styled PDF in memory from markdown-formatted text using ReportLab."""
    stream = BytesIO()
    left_margin = 48
    right_margin = 48
    avail_width = letter[0] - left_margin - right_margin

    doc = SimpleDocTemplate(
        stream,
        pagesize=letter,
        leftMargin=left_margin,
        rightMargin=right_margin,
        topMargin=48,
        bottomMargin=48,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=14,
    )
    body_style = ParagraphStyle(
        "DocBody",
        parent=styles["Normal"],
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#111827"),
        spaceAfter=4,
    )
    numbered_style = ParagraphStyle(
        "DocNumbered",
        parent=body_style,
        leftIndent=18,
        firstLineIndent=-14,
        spaceBefore=3,
        spaceAfter=4,
    )
    bullet_style = ParagraphStyle(
        "DocBullet",
        parent=body_style,
        leftIndent=22,
        bulletIndent=10,
        spaceAfter=3,
    )
    sub_bullet_style = ParagraphStyle(
        "DocSubBullet",
        parent=body_style,
        leftIndent=38,
        bulletIndent=26,
        spaceAfter=3,
    )
    h2_style = ParagraphStyle(
        "DocH2",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#1D4ED8"),
        spaceBefore=12,
        spaceAfter=5,
    )
    h3_style = ParagraphStyle(
        "DocH3",
        parent=styles["Heading3"],
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor("#1F2937"),
        spaceBefore=9,
        spaceAfter=3,
    )
    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontSize=9.2,
        leading=13,
        textColor=colors.HexColor("#111827"),
    )
    header_style = ParagraphStyle(
        "TableHeader",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#1E3A8A"),
    )

    clean = (
        content.replace("—", "-")
        .replace("–", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("‘", "'")
        .replace("’", "'")
        .replace("`", "")
    )

    story = [Paragraph(_markdown_inline_to_rl(title), title_style)]
    if subtitle:
        story.append(Paragraph(_markdown_inline_to_rl(subtitle), subtitle_style))
    else:
        story.append(Spacer(1, 8))

    lines = clean.splitlines()
    idx = 0
    while idx < len(lines):
        raw_line = lines[idx]
        leading_spaces = len(raw_line) - len(raw_line.lstrip(" "))
        line = raw_line.strip()

        if not line:
            story.append(Spacer(1, 5))
            idx += 1
            continue

        # Skip horizontal rules (---, ***, ___)
        if re.fullmatch(r"[-*_]{3,}", line):
            story.append(Spacer(1, 6))
            idx += 1
            continue

        # Detect Markdown table block
        if line.startswith("|") and "|" in line[1:]:
            table_block = []
            while idx < len(lines) and lines[idx].strip().startswith("|"):
                table_block.append(lines[idx])
                idx += 1
            tbl = _build_rl_table(table_block, cell_style, header_style, avail_width)
            if tbl is not None:
                story.append(Spacer(1, 4))
                story.append(tbl)
                story.append(Spacer(1, 8))
            continue

        if line.startswith("### ") or line.startswith("#### "):
            heading_txt = line.lstrip("#").strip()
            story.append(Paragraph(_markdown_inline_to_rl(heading_txt), h3_style))
        elif line.startswith("#"):
            heading_txt = line.lstrip("#").strip()
            story.append(Paragraph(_markdown_inline_to_rl(heading_txt), h2_style))
        elif re.match(r"^[-*•]\s+", line):
            item_txt = re.sub(r"^[-*•]\s+", "", line)
            st = sub_bullet_style if leading_spaces >= 2 else bullet_style
            story.append(Paragraph(_markdown_inline_to_rl(item_txt), st, bulletText="•"))
        elif re.match(r"^\d+[\.\)]\s+", line):
            story.append(Paragraph(_markdown_inline_to_rl(line), numbered_style))
        else:
            story.append(Paragraph(_markdown_inline_to_rl(line), body_style))

        idx += 1

    doc.build(story)
    stream.seek(0)
    return stream


def _open_presentation(template_path: Optional[Path]) -> tuple[Presentation, bool]:
    """Open template presentation preserving its native slide dimensions, or create a 16:9 deck."""
    if template_path and template_path.is_file():
        try:
            prs = Presentation(str(template_path))
            return prs, True
        except Exception as exc:
            print(f"Warning: could not open template {template_path}: {exc}")

    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)
    return prs, False


def _set_paragraph_indent(paragraph: Any, margin_left_inches: float, hanging_inches: float) -> None:
    """Apply clean DrawingML left margin and hanging indent so wrapped PPTX lines align."""
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("marL", str(int(margin_left_inches * 914400)))
    pPr.set("indent", str(int(hanging_inches * 914400)))
    # Remove default bullet node if we supply our own bullet glyph
    buNone = pPr.find(qn("a:buNone"))
    if buNone is None:
        from pptx.oxml import parse_xml
        from pptx.oxml.ns import nsdecls

        pPr.append(parse_xml(f"<a:buNone {nsdecls('a')}/>"))


def _get_or_create_cover_slide(prs: Presentation, title_text: str, subtitle_text: str, has_template: bool) -> None:
    """Reuse an existing empty first slide from a template or create a new cover slide."""
    slide_w = prs.slide_width.inches

    if len(prs.slides) > 0:
        cover = prs.slides[0]
        for shape in list(cover.shapes):
            el = shape._element
            el.getparent().remove(el)
    else:
        title_layout = prs.slide_layouts[0] if len(prs.slide_layouts) > 0 else prs.slide_layouts[6]
        cover = prs.slides.add_slide(title_layout)

    title_left = 1.59 if has_template else 1.0
    title_width = 10.15 if has_template else (slide_w - 2.0)
    title_top = 1.90 if has_template else 2.20

    if cover.shapes.title:
        cover.shapes.title.text = title_text
        cover.shapes.title.left = PptInches(title_left)
        cover.shapes.title.top = PptInches(title_top)
        cover.shapes.title.width = PptInches(title_width)
        cover.shapes.title.height = PptInches(1.65)
        cover.shapes.title.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
        cover.shapes.title.text_frame.margin_bottom = PptInches(0.08)
        for p in cover.shapes.title.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.size = PptPt(40)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    else:
        tb = cover.shapes.add_textbox(PptInches(title_left), PptInches(title_top), PptInches(title_width), PptInches(1.65))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.BOTTOM
        tf.margin_bottom = PptInches(0.08)
        p = tf.paragraphs[0]
        p.text = title_text
        p.alignment = PP_ALIGN.CENTER
        p.font.size = PptPt(40)
        p.font.bold = True
        p.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    # Subtle centered accent line matching template style
    line_w = 6.5
    line_left = (slide_w - line_w) / 2
    connector = cover.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        PptInches(line_left),
        PptInches(3.72),
        PptInches(line_left + line_w),
        PptInches(3.72),
    )
    connector.line.color.rgb = RGBColor(0xB8, 0x3B, 0x3B)
    connector.line.width = PptPt(1.75)

    sub_top = 3.92
    if len(cover.placeholders) > 1:
        sub_ph = cover.placeholders[1]
        sub_ph.left = PptInches(title_left)
        sub_ph.top = PptInches(sub_top)
        sub_ph.width = PptInches(title_width)
        sub_ph.height = PptInches(0.9)
        sub_ph.text = subtitle_text
        for p in sub_ph.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.size = PptPt(19)
                r.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)
    else:
        sub_box = cover.shapes.add_textbox(PptInches(title_left), PptInches(sub_top), PptInches(title_width), PptInches(0.9))
        tf = sub_box.text_frame
        tf.word_wrap = True
        sp = tf.paragraphs[0]
        sp.text = subtitle_text
        sp.alignment = PP_ALIGN.CENTER
        sp.font.size = PptPt(19)
        sp.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)


def build_pptx_from_slides(
    deck_title: str,
    slides_data: List[Dict[str, Any]],
    template_path: Optional[Path] = None,
    subtitle: str = "Generated by EduGen AI",
) -> BytesIO:
    """Build a clean widescreen PowerPoint deck in memory."""
    prs, has_template = _open_presentation(template_path)
    _get_or_create_cover_slide(prs, deck_title, subtitle, has_template=has_template)

    blank_or_title = prs.slide_layouts[5] if len(prs.slide_layouts) > 5 else prs.slide_layouts[0]
    total_slides = len(slides_data) + 1
    slide_w = prs.slide_width.inches

    # Template1.pptx (13.333 x 7.5) has a horizontal accent line at x=1.59", y=2.02", width=10.51",
    # and bottom artwork starting at y=6.70". Align title and body flush to x=1.59", sitting cleanly
    # immediately above (bottom-anchored) and below the y=2.02" accent line.
    content_left = 1.59 if has_template else 0.9
    content_width = 10.51 if has_template else (slide_w - 1.8)
    title_top = 0.78 if has_template else 0.45
    title_height = 1.15
    body_top = 2.18 if has_template else 1.70
    body_height = 4.05 if has_template else 4.90
    footer_top = 6.28 if has_template else 6.85

    for idx, slide_item in enumerate(slides_data, start=2):
        slide = prs.slides.add_slide(blank_or_title)
        for shape in list(slide.placeholders):
            if shape != slide.shapes.title:
                el = shape._element
                el.getparent().remove(el)

        if slide.shapes.title:
            title_shape = slide.shapes.title
            title_shape.text = slide_item.get("title", "Slide")
            title_shape.left = PptInches(content_left)
            title_shape.top = PptInches(title_top)
            title_shape.width = PptInches(content_width)
            title_shape.height = PptInches(title_height)
            tf_t = title_shape.text_frame
            tf_t.word_wrap = True
            tf_t.vertical_anchor = MSO_ANCHOR.BOTTOM
            tf_t.margin_left = PptInches(0.0)
            tf_t.margin_right = PptInches(0.0)
            tf_t.margin_bottom = PptInches(0.06)
            for p in tf_t.paragraphs:
                p.alignment = PP_ALIGN.LEFT
                for r in p.runs:
                    r.font.size = PptPt(26)
                    r.font.bold = True
                    r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
        else:
            tb = slide.shapes.add_textbox(PptInches(content_left), PptInches(title_top), PptInches(content_width), PptInches(title_height))
            tf_t = tb.text_frame
            tf_t.word_wrap = True
            tf_t.vertical_anchor = MSO_ANCHOR.BOTTOM
            tf_t.margin_left = PptInches(0.0)
            tf_t.margin_bottom = PptInches(0.06)
            p = tf_t.paragraphs[0]
            p.text = slide_item.get("title", "Slide")
            p.font.size = PptPt(26)
            p.font.bold = True
            p.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

        body_box = slide.shapes.add_textbox(PptInches(content_left), PptInches(body_top), PptInches(content_width), PptInches(body_height))
        tf = body_box.text_frame
        tf.word_wrap = True
        tf.margin_left = PptInches(0.0)
        tf.margin_right = PptInches(0.0)
        tf.margin_top = PptInches(0.04)

        paragraph_text = slide_item.get("paragraph", "")
        if paragraph_text:
            p = tf.paragraphs[0]
            p.text = paragraph_text
            p.font.size = PptPt(16)
            p.space_after = PptPt(10)
            first_used = True
        else:
            first_used = False

        for point in slide_item.get("points", []):
            p = tf.paragraphs[0] if not first_used else tf.add_paragraph()
            first_used = True
            p.level = 0
            p.text = "•  " + point.get("text", "")
            p.font.size = PptPt(17)
            p.font.bold = True
            p.space_before = PptPt(6)
            p.space_after = PptPt(3)
            _set_paragraph_indent(p, margin_left_inches=0.32, hanging_inches=-0.32)

            for sec in point.get("secondaries", []):
                sp = tf.add_paragraph()
                sp.level = 1
                sp.text = "–  " + sec
                sp.font.size = PptPt(14.5)
                sp.font.color.rgb = RGBColor(0x37, 0x41, 0x51)
                sp.space_after = PptPt(3)
                _set_paragraph_indent(sp, margin_left_inches=0.68, hanging_inches=-0.26)

        footer_box = slide.shapes.add_textbox(PptInches(content_left), PptInches(footer_top), PptInches(content_width), PptInches(0.35))
        fp = footer_box.text_frame.paragraphs[0]
        fp.text = f"{deck_title}  •  Slide {idx} of {total_slides}"
        fp.alignment = PP_ALIGN.RIGHT
        fp.font.size = PptPt(10.5)
        fp.font.color.rgb = RGBColor(0x6B, 0x72, 0x80)

    stream = BytesIO()
    prs.save(stream)
    stream.seek(0)
    return stream


def build_quiz_pptx(
    deck_title: str,
    questions: List[Dict[str, Any]],
    template_path: Optional[Path] = None,
) -> BytesIO:
    """Build an interactive-style Q&A PowerPoint quiz deck in memory."""
    prs, has_template = _open_presentation(template_path)
    _get_or_create_cover_slide(
        prs,
        deck_title,
        f"{len(questions)} Practice Questions • EduGen AI",
        has_template=has_template,
    )

    content_layout = prs.slide_layouts[1] if len(prs.slide_layouts) > 1 else prs.slide_layouts[0]
    labels = ["A", "B", "C", "D"]

    for idx, q in enumerate(questions, start=1):
        q_slide = prs.slides.add_slide(content_layout)
        q_title = q_slide.shapes.title
        q_title.text = f"Question {idx}"
        if has_template:
            q_title.left = PptInches(1.59)
            q_title.top = PptInches(0.78)
            q_title.width = PptInches(10.51)
            q_title.height = PptInches(1.15)
        q_title.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
        q_title.text_frame.margin_left = PptInches(0.0)
        q_title.text_frame.margin_bottom = PptInches(0.06)
        for p in q_title.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = PptPt(26)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

        if len(q_slide.placeholders) > 1:
            q_body = q_slide.placeholders[1]
            if has_template:
                q_body.left = PptInches(1.59)
                q_body.top = PptInches(2.18)
                q_body.width = PptInches(10.51)
            tf = q_body.text_frame
            tf.word_wrap = True
            tf.margin_left = PptInches(0.0)
            p = tf.paragraphs[0]
            p.text = q.get("question", "")
            p.font.size = PptPt(17)
            p.font.bold = True
            p.space_after = PptPt(10)

            for i, opt in enumerate(q.get("options", [])):
                op = tf.add_paragraph()
                label = labels[i] if i < len(labels) else str(i + 1)
                op.text = f"{label}.  {opt}"
                op.font.size = PptPt(15.5)
                op.space_after = PptPt(5)
                _set_paragraph_indent(op, margin_left_inches=0.40, hanging_inches=-0.30)

        a_slide = prs.slides.add_slide(content_layout)
        a_title = a_slide.shapes.title
        a_title.text = f"Answer {idx}"
        if has_template:
            a_title.left = PptInches(1.59)
            a_title.top = PptInches(0.78)
            a_title.width = PptInches(10.51)
            a_title.height = PptInches(1.15)
        a_title.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
        a_title.text_frame.margin_left = PptInches(0.0)
        a_title.text_frame.margin_bottom = PptInches(0.06)
        for p in a_title.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = PptPt(26)
                r.font.bold = True
                r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

        if len(a_slide.placeholders) > 1:
            a_body = a_slide.placeholders[1]
            if has_template:
                a_body.left = PptInches(1.59)
                a_body.top = PptInches(2.18)
                a_body.width = PptInches(10.51)
            tf = a_body.text_frame
            tf.word_wrap = True
            tf.margin_left = PptInches(0.0)
            p = tf.paragraphs[0]
            p.text = f"Correct Answer: {q.get('answer', '')}"
            p.font.size = PptPt(20)
            p.font.bold = True
            p.space_after = PptPt(10)
            if q.get("explanation"):
                ep = tf.add_paragraph()
                ep.text = f"Explanation: {q['explanation']}"
                ep.font.size = PptPt(16)

    stream = BytesIO()
    prs.save(stream)
    stream.seek(0)
    return stream
