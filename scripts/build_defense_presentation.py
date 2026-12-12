"""
scripts/build_defense_presentation.py
-------------------------------------
Builds the concise 11-slide storytelling DEPI Capstone Graduation Defense PowerPoint
(.pptx) with native OpenXML transitions, staggered animations, official logos,
high-DPI diagrams & cropped live screenshots, bold color-highlighted typography,
team & mentor attribution, and speaker notes.
"""

import os
import re
import subprocess
from typing import Dict, List, Optional, Tuple

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
DIAGRAMS_DIR = os.path.join(DOCS_DIR, "assets", "diagrams")
SCREENSHOTS_DIR = os.path.join(DOCS_DIR, "assets", "screenshots")
LOGOS_DIR = os.path.join(DOCS_DIR, "assets", "logos")
OUTPUT_PPTX = os.path.join(DOCS_DIR, "04_final_reports", "DEPI_Capstone_Presentation.pptx")
TMP_ASSETS_DIR = "/tmp/depi_pptx_assets"

# Widescreen 16:9 Canvas
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 11

# Executive Color Palette
NAVY_DARK = RGBColor(11, 25, 44)  # #0B192C
NAVY = RGBColor(15, 41, 66)  # #0F2942
BLUE = RGBColor(29, 78, 216)  # #1D4ED8
SKY = RGBColor(56, 189, 248)  # #38BDF8
EMERALD = RGBColor(5, 150, 105)  # #059669
EMERALD_BRIGHT = RGBColor(16, 185, 129)  # #10B981
TEAL = RGBColor(15, 118, 110)  # #0F766E
AMBER = RGBColor(217, 119, 6)  # #D97706
AMBER_BRIGHT = RGBColor(245, 158, 11)  # #F59E0B
RED = RGBColor(220, 38, 38)  # #DC2626
CORAL_BRIGHT = RGBColor(248, 113, 113)  # #F87171
SLATE_900 = RGBColor(15, 23, 42)  # #0F172A
SLATE_800 = RGBColor(30, 41, 59)  # #1E293B
SLATE_700 = RGBColor(51, 65, 85)  # #334155
SLATE_500 = RGBColor(100, 116, 139)  # #64748B
SLATE_200 = RGBColor(226, 232, 240)  # #E2E8F0
SLATE_100 = RGBColor(241, 245, 249)  # #F1F5F9
LIGHT_BG = RGBColor(248, 250, 252)  # #F8FAFC
WHITE = RGBColor(255, 255, 255)
BLUE_TINT = RGBColor(239, 246, 255)
EMERALD_TINT = RGBColor(236, 253, 245)
AMBER_TINT = RGBColor(255, 251, 235)
RED_TINT = RGBColor(254, 242, 242)

COLOR_TOKENS: Dict[str, RGBColor] = {
    "navy": NAVY,
    "blue": BLUE,
    "sky": SKY,
    "emerald": EMERALD,
    "green": EMERALD_BRIGHT,
    "teal": TEAL,
    "amber": AMBER,
    "gold": AMBER_BRIGHT,
    "red": RED,
    "coral": CORAL_BRIGHT,
    "white": WHITE,
    "slate": SLATE_800,
}

FONT_FAMILY = "Calibri"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
TOKEN_RE = re.compile(r"\{\{([a-z]+):([^}]+)\}\}")


# ---------------------------------------------------------------------------
# High-DPI Asset Preparation (Logos, Cropped Screenshots, Widescreen ERD)
# ---------------------------------------------------------------------------
def _prepare_assets() -> Dict[str, str]:
    """Generates high-DPI assets and tightly cropped screenshots in /tmp."""
    os.makedirs(TMP_ASSETS_DIR, exist_ok=True)

    eyouth_hi = os.path.join(TMP_ASSETS_DIR, "eyouth_logo_hi.png")
    eyouth_svg = os.path.join(LOGOS_DIR, "eyouth_logo.svg")
    subprocess.run(
        ["rsvg-convert", "-w", "1200", eyouth_svg, "-o", eyouth_hi],
        check=True,
    )

    # Tight high-zoom crops of live screenshots (removing empty sidebars/margins)
    crops = {
        "airflow_graph": (
            os.path.join(SCREENSHOTS_DIR, "02_airflow_dag_graph_success.png"),
            (10, 125, 1430, 815),
        ),
        "airflow_logs": (
            os.path.join(SCREENSHOTS_DIR, "03_airflow_task_logs.png"),
            (515, 735, 1425, 868),
        ),
        "dash_exec": (
            os.path.join(SCREENSHOTS_DIR, "04_dashboard_screen1_executive.png"),
            (365, 92, 1395, 792),
        ),
        "dash_dlq": (
            os.path.join(SCREENSHOTS_DIR, "07_dashboard_screen4_quality_dlq.png"),
            (55, 90, 1385, 650),
        ),
    }
    paths: Dict[str, str] = {"eyouth_hi": eyouth_hi}
    for key, (src, box) in crops.items():
        dst = os.path.join(TMP_ASSETS_DIR, f"{key}_crop.png")
        with Image.open(src) as im:
            cropped = im.crop(box)
            cropped.save(dst, format="PNG")
        paths[key] = dst

    paths["star_schema_hd"] = _render_widescreen_star_schema(
        os.path.join(TMP_ASSETS_DIR, "star_schema_hd.png")
    )
    return paths


def _render_widescreen_star_schema(out_path: str) -> str:
    """Renders an ultra-sharp 2x retina widescreen Star Schema ERD using Chrome."""
    html_path = os.path.join(TMP_ASSETS_DIR, "star_schema_hd.html")
    html_doc = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1400px; height: 540px;
    background: #F8FAFC;
    font-family: 'Segoe UI', Roboto, Arial, sans-serif;
    position: relative;
    overflow: hidden;
  }
  svg.links {
    position: absolute; inset: 0; width: 1400px; height: 540px; pointer-events: none;
  }
  .tbl {
    position: absolute;
    background: #FFFFFF;
    border-radius: 12px;
    box-shadow: 0 8px 24px rgba(15, 41, 66, 0.12);
    overflow: hidden;
    border: 2.5px solid #CBD5E1;
  }
  .hdr {
    padding: 10px 14px;
    color: #FFFFFF;
    font-weight: 800;
    font-size: 16px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .badge {
    font-size: 12px;
    font-weight: 700;
    padding: 2px 9px;
    border-radius: 99px;
    background: rgba(255,255,255,0.22);
  }
  .rows { padding: 8px 14px 10px 14px; }
  .row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 4px 0;
    border-bottom: 1px solid #F1F5F9;
    font-size: 13.5px;
    color: #1E293B;
  }
  .row:last-child { border-bottom: none; }
  .col { font-weight: 700; font-family: 'Consolas', monospace; }
  .typ { font-size: 12px; color: #64748B; font-weight: 600; }
  .pk { color: #059669; background: #ECFDF5; padding: 1px 6px; border-radius: 4px;
        font-size: 11px; font-weight: 800; margin-right: 6px; }
  .fk { color: #1D4ED8; background: #EFF6FF; padding: 1px 6px; border-radius: 4px;
        font-size: 11px; font-weight: 800; margin-right: 6px; }
  .uq { color: #D97706; background: #FFFBEB; padding: 1px 6px; border-radius: 4px;
        font-size: 11px; font-weight: 800; margin-right: 6px; }

  #fact { left: 485px; top: 24px; width: 430px; border-color: #1D4ED8; }
  #fact .hdr { background: linear-gradient(135deg, #0F2942, #1D4ED8); }

  #cust { left: 26px; top: 55px; width: 365px; border-color: #0F766E; }
  #cust .hdr { background: linear-gradient(135deg, #0F766E, #059669); }

  #prod { left: 1005px; top: 24px; width: 370px; border-color: #D97706; }
  #prod .hdr { background: linear-gradient(135deg, #B45309, #D97706); }

  #date { left: 1005px; top: 288px; width: 370px; border-color: #0284C7; }
  #date .hdr { background: linear-gradient(135deg, #0369A1, #0284C7); }

  .fk-lbl {
    font-size: 13px; font-weight: 800; fill: #0F2942;
    font-family: 'Segoe UI', Arial, sans-serif;
  }
</style>
</head>
<body>
  <svg class="links" viewBox="0 0 1400 540">
    <defs>
      <marker id="arr" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto">
        <path d="M0,1 L9,5 L0,9 Z" fill="#1D4ED8"/>
      </marker>
    </defs>
    <!-- dim_customer (1) -> fact_sales (N) -->
    <path d="M 391 175 L 485 175" stroke="#0F766E" stroke-width="3.5" fill="none"
          marker-end="url(#arr)"/>
    <text x="415" y="164" class="fk-lbl">1 : N</text>

    <!-- dim_product (1) -> fact_sales (N) -->
    <path d="M 1005 140 L 915 140" stroke="#D97706" stroke-width="3.5" fill="none"
          marker-end="url(#arr)"/>
    <text x="942" y="128" class="fk-lbl">1 : N</text>

    <!-- dim_date (1) -> fact_sales (N) -->
    <path d="M 1005 385 L 955 385 L 955 215 L 915 215" stroke="#0284C7" stroke-width="3.5"
          fill="none" marker-end="url(#arr)"/>
    <text x="935" y="405" class="fk-lbl">1 : N</text>
  </svg>

  <div id="cust" class="tbl">
    <div class="hdr"><span>gold.dim_customer</span><span class="badge">250,000 rows</span></div>
    <div class="rows">
      <div class="row"><span><span class="pk">PK</span><span class="col">customer_key</span>
        </span><span class="typ">SERIAL</span></div>
      <div class="row"><span><span class="uq">UQ</span><span class="col">customer_id</span>
        </span><span class="typ">VARCHAR(100)</span></div>
      <div class="row"><span><span class="col">first_name, last_name</span></span>
        <span class="typ">VARCHAR(100)</span></div>
      <div class="row"><span><span class="col">email_masked</span></span>
        <span class="typ">PII Masked</span></div>
      <div class="row"><span><span class="col">phone_masked</span></span>
        <span class="typ">PII Masked</span></div>
      <div class="row"><span><span class="col">city, state, country</span></span>
        <span class="typ">Geography</span></div>
      <div class="row"><span><span class="col">is_active, _is_current</span></span>
        <span class="typ">SCD / Partial Idx</span></div>
    </div>
  </div>

  <div id="fact" class="tbl">
    <div class="hdr"><span>gold.fact_sales (Central Fact)</span>
      <span class="badge">963 verified</span></div>
    <div class="rows">
      <div class="row"><span><span class="pk">PK</span><span class="col">sales_key</span>
        </span><span class="typ">BIGSERIAL</span></div>
      <div class="row"><span><span class="uq">UQ</span>
        <span class="col">order_id + order_item_id</span></span>
        <span class="typ">Idempotent Key</span></div>
      <div class="row"><span><span class="fk">FK</span><span class="col">customer_key</span>
        </span><span class="typ">→ dim_customer</span></div>
      <div class="row"><span><span class="fk">FK</span><span class="col">product_key</span>
        </span><span class="typ">→ dim_product</span></div>
      <div class="row"><span><span class="fk">FK</span><span class="col">date_key</span>
        </span><span class="typ">→ dim_date</span></div>
      <div class="row"><span><span class="col">quantity, unit_price</span></span>
        <span class="typ">INT / NUMERIC</span></div>
      <div class="row"><span><span class="col">discount_amount</span></span>
        <span class="typ">NUMERIC(12,2)</span></div>
      <div class="row"><span><span class="col">tax_amount (14% VAT)</span></span>
        <span class="typ">NUMERIC(12,2)</span></div>
      <div class="row"><span><span class="col">gross_revenue, net_revenue</span></span>
        <span class="typ">Core KPIs</span></div>
      <div class="row"><span><span class="col">payment_method, _batch_id</span></span>
        <span class="typ">Audit Lineage</span></div>
    </div>
  </div>

  <div id="prod" class="tbl">
    <div class="hdr"><span>gold.dim_product</span><span class="badge">50 rows</span></div>
    <div class="rows">
      <div class="row"><span><span class="pk">PK</span><span class="col">product_key</span>
        </span><span class="typ">SERIAL</span></div>
      <div class="row"><span><span class="uq">UQ</span>
        <span class="col">product_id + source_system</span></span>
        <span class="typ">API / Scraper</span></div>
      <div class="row"><span><span class="col">title, category</span></span>
        <span class="typ">VARCHAR</span></div>
      <div class="row"><span><span class="col">base_price, current_retail_price</span>
        </span><span class="typ">NUMERIC(12,2)</span></div>
      <div class="row"><span><span class="col">rating_rate, is_available</span></span>
        <span class="typ">Catalog</span></div>
    </div>
  </div>

  <div id="date" class="tbl">
    <div class="hdr"><span>gold.dim_date</span><span class="badge">1,461 days</span></div>
    <div class="rows">
      <div class="row"><span><span class="pk">PK</span><span class="col">date_key</span>
        </span><span class="typ">INT (YYYYMMDD)</span></div>
      <div class="row"><span><span class="uq">UQ</span><span class="col">full_date</span>
        </span><span class="typ">2024 – 2027</span></div>
      <div class="row"><span><span class="col">day_name, month_name, year</span></span>
        <span class="typ">Calendar</span></div>
      <div class="row"><span><span class="col">is_weekend, fiscal_quarter</span></span>
        <span class="typ">Egypt Fiscal</span></div>
    </div>
  </div>
</body>
</html>"""
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)

    subprocess.run(
        [
            "/usr/bin/google-chrome-stable",
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--window-size=1400,540",
            "--force-device-scale-factor=2",
            f"--screenshot={out_path}",
            f"file://{html_path}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_path


# ---------------------------------------------------------------------------
# Shape & Rich-Text Primitives (Large Readable Fonts + Inline Bold Color)
# ---------------------------------------------------------------------------
def _set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: Optional[RGBColor] = None,
    line_color: Optional[RGBColor] = None,
    line_width_pt: float = 1.0,
    rounded: bool = False,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(
        shape_type, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    if rounded and len(shp.adjustments) > 0:
        shp.adjustments[0] = 0.06
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if line_color is not None:
        shp.line.color.rgb = line_color
        shp.line.width = Pt(line_width_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def _append_rich_runs(
    p,
    markup: str,
    font_size: float,
    base_color: RGBColor,
    base_bold: bool = False,
) -> None:
    """Parses {{color:highlighted text}} tokens into bold colored runs."""
    pos = 0
    for match in TOKEN_RE.finditer(markup):
        if match.start() > pos:
            r = p.add_run()
            r.text = markup[pos:match.start()]
            r.font.name = FONT_FAMILY
            r.font.size = Pt(font_size)
            r.font.bold = base_bold
            r.font.color.rgb = base_color
        tok_color = COLOR_TOKENS.get(match.group(1), base_color)
        r_hi = p.add_run()
        r_hi.text = match.group(2)
        r_hi.font.name = FONT_FAMILY
        r_hi.font.size = Pt(font_size)
        r_hi.font.bold = True
        r_hi.font.color.rgb = tok_color
        pos = match.end()
    if pos < len(markup):
        r_tail = p.add_run()
        r_tail.text = markup[pos:]
        r_tail.font.name = FONT_FAMILY
        r_tail.font.size = Pt(font_size)
        r_tail.font.bold = base_bold
        r_tail.font.color.rgb = base_color


def _add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: float = 15,
    bold: bool = False,
    color: RGBColor = SLATE_800,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    font_name: str = FONT_FAMILY,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.06)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = 1.18
        if "{{" in line:
            _append_rich_runs(p, line, font_size, color, base_bold=bold)
        else:
            run = p.add_run()
            run.text = line
            run.font.name = font_name
            run.font.size = Pt(font_size)
            run.font.bold = bold
            run.font.color.rgb = color
    return tb


def _add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: List[Tuple[str, str]],
    font_size: float = 14.5,
    title_color: RGBColor = NAVY,
    body_color: RGBColor = SLATE_700,
    space_after: int = 10,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.2
        if lead:
            r1 = p.add_run()
            r1.text = f"{lead} "
            r1.font.name = FONT_FAMILY
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = title_color
        _append_rich_runs(p, body, font_size, body_color, base_bold=False)
    return tb


def _add_picture_fit(
    slide,
    img_path: str,
    left: float,
    top: float,
    max_w: float,
    max_h: float,
    border_color: Optional[RGBColor] = None,
):
    with Image.open(img_path) as im:
        px_w, px_h = im.size
    ratio = min(max_w / px_w, max_h / px_h)
    draw_w = px_w * ratio
    draw_h = px_h * ratio
    x = left + (max_w - draw_w) / 2.0
    y = top + (max_h - draw_h) / 2.0
    pic = slide.shapes.add_picture(
        img_path, Inches(x), Inches(y), width=Inches(draw_w), height=Inches(draw_h)
    )
    if border_color is not None:
        pic.line.color.rgb = border_color
        pic.line.width = Pt(1.0)
    return pic


def _add_header(
    slide,
    kicker: str,
    title: str,
    slide_num: int,
    dark: bool = False,
) -> List:
    if dark:
        _set_bg(slide, NAVY_DARK)
        _add_rect(slide, 0, 0, 13.333, 0.08, fill_color=SKY)
        k_shp = _add_textbox(
            slide, 0.65, 0.24, 9.0, 0.3, kicker.upper(), font_size=11, bold=True, color=SKY
        )
        t_shp = _add_textbox(
            slide, 0.65, 0.50, 12.0, 0.55, title, font_size=25, bold=True, color=WHITE
        )
        _add_rect(slide, 0.65, 1.12, 12.03, 0.02, fill_color=SLATE_700)
        _add_textbox(
            slide,
            0.65,
            7.10,
            12.03,
            0.28,
            f"DEPI Capstone  •  Bola Gehad & Mohammed Ali   |   {slide_num} / {TOTAL_SLIDES}",
            font_size=10,
            bold=False,
            color=SLATE_500,
            align=PP_ALIGN.RIGHT,
        )
    else:
        _set_bg(slide, LIGHT_BG)
        _add_rect(slide, 0, 0, 13.333, 0.08, fill_color=NAVY)
        k_shp = _add_textbox(
            slide, 0.65, 0.24, 9.0, 0.3, kicker.upper(), font_size=11, bold=True, color=BLUE
        )
        t_shp = _add_textbox(
            slide, 0.65, 0.50, 12.0, 0.55, title, font_size=25, bold=True, color=NAVY
        )
        _add_rect(slide, 0.65, 1.10, 12.03, 0.025, fill_color=SLATE_200)
        _add_textbox(
            slide,
            0.65,
            7.10,
            12.03,
            0.28,
            f"E-Commerce Data Integration & Analytics Pipeline   |   {slide_num} / {TOTAL_SLIDES}",
            font_size=10,
            bold=False,
            color=SLATE_500,
            align=PP_ALIGN.RIGHT,
        )
    return [k_shp, t_shp]


def _set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text.strip()


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    accent_color: RGBColor,
    title: str,
    body_items: List[Tuple[str, str]],
    bg_color: RGBColor = WHITE,
    title_size: float = 17,
    body_size: float = 14.5,
    space_after: int = 9,
) -> List:
    card = _add_rect(
        slide,
        left,
        top,
        width,
        height,
        fill_color=bg_color,
        line_color=SLATE_200,
        line_width_pt=1.2,
        rounded=True,
    )
    accent = _add_rect(slide, left, top + 0.10, 0.09, height - 0.20, fill_color=accent_color)
    t_shp = _add_textbox(
        slide,
        left + 0.22,
        top + 0.14,
        width - 0.34,
        0.40,
        title,
        font_size=title_size,
        bold=True,
        color=NAVY,
    )
    b_shp = _add_bullets(
        slide,
        left + 0.22,
        top + 0.58,
        width - 0.34,
        height - 0.68,
        body_items,
        font_size=body_size,
        title_color=accent_color,
        body_color=SLATE_700,
        space_after=space_after,
    )
    return [card, accent, t_shp, b_shp]


# ---------------------------------------------------------------------------
# Native OpenXML Slide Transitions & Staggered Entrance Animations
# ---------------------------------------------------------------------------
TRANSITION_MAP: Dict[str, str] = {
    "fade": f'<p:transition xmlns:p="{P_NS}" spd="med" advClick="1"><p:fade/></p:transition>',
    "push_left": (
        f'<p:transition xmlns:p="{P_NS}" spd="med" advClick="1">'
        '<p:push dir="r"/></p:transition>'
    ),
    "wipe_right": (
        f'<p:transition xmlns:p="{P_NS}" spd="med" advClick="1">'
        '<p:wipe dir="r"/></p:transition>'
    ),
    "cover_left": (
        f'<p:transition xmlns:p="{P_NS}" spd="med" advClick="1">'
        '<p:cover dir="l"/></p:transition>'
    ),
    "split_out": (
        f'<p:transition xmlns:p="{P_NS}" spd="med" advClick="1">'
        '<p:split orient="vert" dir="out"/></p:transition>'
    ),
}


def apply_transition(slide, kind: str = "fade") -> None:
    """Inserts a native ECMA-376 <p:transition> element in valid schema order."""
    sld = slide._element
    existing = sld.find(f"{{{P_NS}}}transition")
    if existing is not None:
        sld.remove(existing)
    trans_el = etree.fromstring(TRANSITION_MAP.get(kind, TRANSITION_MAP["fade"]))
    timing = sld.find(f"{{{P_NS}}}timing")
    ext_lst = sld.find(f"{{{P_NS}}}extLst")
    if timing is not None:
        sld.insert(list(sld).index(timing), trans_el)
    elif ext_lst is not None:
        sld.insert(list(sld).index(ext_lst), trans_el)
    else:
        sld.append(trans_el)


def _build_effect_xml(
    spid: int,
    style: str,
    node_type: str,
    delay_ms: int,
    dur_ms: int,
    counter: List[int],
) -> str:
    """Builds a valid ECMA-376 entrance animation block for a target shape ID."""

    def nid() -> int:
        counter[0] += 1
        return counter[0]

    presets = {
        "fade": (10, 0, "fade", None),
        "wipe_right": (22, 8, "wipe(left)", None),
        "wipe_down": (22, 1, "wipe(up)", None),
        "box_out": (23, 16, "box(out)", None),
        "float_up": (2, 4, "fade", ("ppt_y", "#ppt_y+0.05", "#ppt_y")),
        "fly_left": (2, 8, "fade", ("ppt_x", "#ppt_x-0.06", "#ppt_x")),
        "fly_right": (2, 2, "fade", ("ppt_x", "#ppt_x+0.06", "#ppt_x")),
    }
    preset_id, subtype, filter_str, motion = presets.get(style, presets["fade"])

    outer_par_id = nid()
    effect_ctn_id = nid()
    set_ctn_id = nid()
    anim_eff_id = nid()

    motion_xml = ""
    if motion is not None:
        attr_name, v_from, v_to = motion
        anim_mot_id = nid()
        motion_xml = f"""
        <p:anim calcmode="lin" valueType="num">
          <p:cBhvr>
            <p:cTn id="{anim_mot_id}" dur="{dur_ms}" fill="hold"/>
            <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
            <p:attrNameLst><p:attrName>{attr_name}</p:attrName></p:attrNameLst>
          </p:cBhvr>
          <p:tavLst>
            <p:tav tm="0"><p:val><p:strVal val="{v_from}"/></p:val></p:tav>
            <p:tav tm="100000"><p:val><p:strVal val="{v_to}"/></p:val></p:tav>
          </p:tavLst>
        </p:anim>"""

    return f"""
    <p:par>
      <p:cTn id="{outer_par_id}" fill="hold">
        <p:stCondLst><p:cond delay="{delay_ms}"/></p:stCondLst>
        <p:childTnLst>
          <p:par>
            <p:cTn id="{effect_ctn_id}" presetID="{preset_id}" presetClass="entr"
                   presetSubtype="{subtype}" fill="hold" nodeType="{node_type}">
              <p:stCondLst><p:cond delay="0"/></p:stCondLst>
              <p:childTnLst>
                <p:set>
                  <p:cBhvr>
                    <p:cTn id="{set_ctn_id}" dur="1" fill="hold">
                      <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                    </p:cTn>
                    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                    <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
                  </p:cBhvr>
                  <p:to><p:strVal val="visible"/></p:to>
                </p:set>
                <p:animEffect transition="in" filter="{filter_str}">
                  <p:cBhvr>
                    <p:cTn id="{anim_eff_id}" dur="{dur_ms}"/>
                    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                  </p:cBhvr>
                </p:animEffect>{motion_xml}
              </p:childTnLst>
            </p:cTn>
          </p:par>
        </p:childTnLst>
      </p:cTn>
    </p:par>"""


def apply_animations(
    slide,
    beats: List[Tuple[str, List[Tuple[object, str, int, int]]]],
) -> None:
    """Injects staggered PowerPoint entrance animations into slide._element."""
    sld = slide._element
    existing = sld.find(f"{{{P_NS}}}timing")
    if existing is not None:
        sld.remove(existing)

    counter = [2]
    seq_children: List[str] = []
    bld_spids: List[int] = []
    seen_spids = set()

    def _flatten(obj) -> List:
        if obj is None:
            return []
        if isinstance(obj, (list, tuple)):
            out: List = []
            for item in obj:
                out.extend(_flatten(item))
            return out
        return [obj]

    for beat_mode, items in beats:
        beat_pars: List[str] = []
        first_in_beat = True
        for target, style, delay_ms, dur_ms in items:
            for shp in _flatten(target):
                spid = int(shp.shape_id)
                if spid not in seen_spids:
                    seen_spids.add(spid)
                    bld_spids.append(spid)
                if first_in_beat:
                    node_type = "clickEffect" if beat_mode == "click" else "withEffect"
                    first_in_beat = False
                else:
                    node_type = "withEffect"
                beat_pars.append(
                    _build_effect_xml(spid, style, node_type, delay_ms, dur_ms, counter)
                )

        if beat_pars:
            counter[0] += 1
            group_id = counter[0]
            cond_delay = "indefinite" if beat_mode == "click" else "0"
            seq_children.append(
                f"""
                <p:par>
                  <p:cTn id="{group_id}" fill="hold">
                    <p:stCondLst><p:cond delay="{cond_delay}"/></p:stCondLst>
                    <p:childTnLst>{"".join(beat_pars)}</p:childTnLst>
                  </p:cTn>
                </p:par>"""
            )

    bld_xml = "".join(f'<p:bldP spid="{s}" grpId="0" animBg="1"/>' for s in bld_spids)
    timing_xml = f"""
    <p:timing xmlns:p="{P_NS}">
      <p:tnLst>
        <p:par>
          <p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
            <p:childTnLst>
              <p:seq concurrent="1" nextAc="seek">
                <p:cTn id="2" dur="indefinite" nodeType="mainSeq">
                  <p:childTnLst>{"".join(seq_children)}</p:childTnLst>
                </p:cTn>
                <p:prevCondLst>
                  <p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:prevCondLst>
                <p:nextCondLst>
                  <p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:nextCondLst>
              </p:seq>
            </p:childTnLst>
          </p:cTn>
        </p:par>
      </p:tnLst>
      <p:bldLst>{bld_xml}</p:bldLst>
    </p:timing>"""

    timing_el = etree.fromstring(timing_xml)
    ext_lst = sld.find(f"{{{P_NS}}}extLst")
    if ext_lst is not None:
        sld.insert(list(sld).index(ext_lst), timing_el)
    else:
        sld.append(timing_el)


# ---------------------------------------------------------------------------
# Slide Builders (11 Storytelling Slides)
# ---------------------------------------------------------------------------
def build_presentation() -> str:
    assets = _prepare_assets()
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank_layout = prs.slide_layouts[6]

    depi_logo = os.path.join(LOGOS_DIR, "depi_logo.png")
    eyouth_logo = assets["eyouth_hi"]
    mcit_logo = os.path.join(LOGOS_DIR, "mcit_logo.png")

    # =========================================================================
    # SLIDE 1: Clean Official Cover Slide (Team + Mentor & Supervisor)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    _set_bg(s1, NAVY_DARK)
    logo_banner = _add_rect(s1, 0, 0, 13.333, 1.32, fill_color=WHITE)
    accent_strip = _add_rect(s1, 0, 1.32, 13.333, 0.07, fill_color=AMBER_BRIGHT)
    l_depi = _add_picture_fit(s1, depi_logo, 0.70, 0.14, 1.85, 1.04)
    l_eyouth = _add_picture_fit(s1, eyouth_logo, 5.46, 0.24, 2.40, 0.82)
    l_mcit = _add_picture_fit(s1, mcit_logo, 10.30, 0.16, 2.35, 0.98)

    kicker_1 = _add_textbox(
        s1,
        0.9,
        1.78,
        11.5,
        0.38,
        "DIGITAL EGYPT PIONEERS INITIATIVE (DEPI)  •  DATA ENGINEERING CAPSTONE",
        font_size=13,
        bold=True,
        color=SKY,
        align=PP_ALIGN.CENTER,
    )
    title_1 = _add_textbox(
        s1,
        0.9,
        2.32,
        11.5,
        1.55,
        "E-Commerce Data Integration\n& Analytics Pipeline",
        font_size=40,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
    )
    sub_1 = _add_textbox(
        s1,
        1.4,
        3.98,
        10.5,
        0.48,
        "Automated Medallion Data Platform from Raw Multi-Source Feeds to Live BI",
        font_size=17,
        bold=False,
        color=SLATE_200,
        align=PP_ALIGN.CENTER,
    )
    rule_1 = _add_rect(s1, 4.66, 4.62, 4.0, 0.05, fill_color=EMERALD_BRIGHT)

    # Clean, well-spaced attribution cards (no overlap, zero clutter)
    team_card = _add_rect(
        s1, 1.25, 5.02, 5.20, 1.80, fill_color=NAVY, line_color=BLUE, line_width_pt=1.5,
        rounded=True,
    )
    team_hdr = _add_textbox(
        s1, 1.55, 5.18, 4.60, 0.36, "TEAM MEMBERS", font_size=12, bold=True, color=AMBER_BRIGHT
    )
    team_names = _add_textbox(
        s1,
        1.55,
        5.58,
        4.60,
        1.05,
        "1.  Bola Gehad Sarofim\n2.  Mohammed Ali Abubaker",
        font_size=18,
        bold=True,
        color=WHITE,
    )

    mentor_card = _add_rect(
        s1, 6.88, 5.02, 5.20, 1.80, fill_color=NAVY, line_color=EMERALD_BRIGHT,
        line_width_pt=1.5, rounded=True,
    )
    mentor_hdr = _add_textbox(
        s1,
        7.18,
        5.18,
        4.60,
        0.36,
        "MENTOR & SUPERVISOR",
        font_size=12,
        bold=True,
        color=EMERALD_BRIGHT,
    )
    mentor_name = _add_textbox(
        s1,
        7.18,
        5.58,
        4.60,
        1.05,
        "Atta Mohammed\n{{sky:DEPI Data Engineering Track  •  Dec 2026}}",
        font_size=18,
        bold=True,
        color=WHITE,
    )

    apply_transition(s1, "fade")
    apply_animations(
        s1,
        [
            (
                "auto",
                [
                    ([logo_banner, accent_strip, l_depi, l_eyouth, l_mcit], "wipe_down", 50, 450),
                    (kicker_1, "fade", 240, 380),
                    (title_1, "float_up", 420, 480),
                    (sub_1, "fade", 650, 400),
                    (rule_1, "wipe_right", 820, 380),
                    ([team_card, team_hdr, team_names], "fly_left", 960, 450),
                    ([mentor_card, mentor_hdr, mentor_name], "fly_right", 1040, 450),
                ],
            )
        ],
    )
    _set_notes(
        s1,
        (
            "Welcome to our DEPI Data Engineering Capstone defense. I am Bola Gehad Sarofim, "
            "presenting with my teammate Mohammed Ali Abubaker, supervised by our mentor "
            "Atta Mohammed. Today we show how we built an automated E-Commerce pipeline."
        ),
    )

    # =========================================================================
    # SLIDE 2: Presentation Outline (Story Roadmap)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    h2 = _add_header(
        s2, "Presentation Outline", "Our Journey: From Broken Silos to Trusted Insights", 2
    )

    outline_items = [
        ("01", BLUE, "The Hook & Problem",
         "Why {{red:72-hour delays}} & {{red:5% dirty data}} blind decision-makers."),
        ("02", TEAL, "Medallion Blueprint",
         "Unifying APIs, web & CSVs across {{blue:Bronze}}, {{amber:Silver}} & {{emerald:Gold}}."),
        ("03", AMBER, "Quality Gate & DLQ",
         "Catching {{amber:100% of bad records}} safely with zero data loss."),
        ("04", NAVY, "Kimball Star Schema",
         "Query-ready {{navy:PostgreSQL 16}} warehouse built for instant KPIs."),
        ("05", EMERALD, "Airflow, Docker & BI",
         "Reproducible {{emerald:7/7 task automation}} & live 4-screen portal."),
        ("06", RED, "Key Findings & Q&A",
         "Verified numbers: {{emerald:97.44% pass rate}}, {{blue:62/62 CI tests}}, & demo."),
    ]
    out_cards = []
    for idx, (num, clr, ttl, desc) in enumerate(outline_items):
        col = idx % 3
        row = idx // 3
        x = 0.65 + col * 4.10
        y = 1.48 + row * 2.65
        box = _add_rect(s2, x, y, 3.83, 2.30, fill_color=WHITE, line_color=clr,
                        line_width_pt=1.5, rounded=True)
        badge = _add_rect(s2, x + 0.22, y + 0.22, 0.72, 0.56, fill_color=clr, rounded=True)
        n_txt = _add_textbox(
            s2, x + 0.22, y + 0.25, 0.72, 0.50, num, font_size=20, bold=True, color=WHITE,
            align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
        )
        t_txt = _add_textbox(s2, x + 1.08, y + 0.25, 2.55, 0.48, ttl, font_size=18, bold=True,
                             color=NAVY, valign=MSO_ANCHOR.MIDDLE)
        d_txt = _add_textbox(s2, x + 0.22, y + 0.98, 3.40, 1.10, desc, font_size=15, bold=False,
                             color=SLATE_700)
        out_cards.append([box, badge, n_txt, t_txt, d_txt])

    apply_transition(s2, "push_left")
    apply_animations(
        s2,
        [
            (
                "auto",
                [
                    (h2, "fade", 0, 280),
                    (out_cards[0], "float_up", 120, 360),
                    (out_cards[1], "float_up", 240, 360),
                    (out_cards[2], "float_up", 360, 360),
                    (out_cards[3], "float_up", 480, 360),
                    (out_cards[4], "float_up", 600, 360),
                    (out_cards[5], "float_up", 720, 360),
                ],
            )
        ],
    )
    _set_notes(
        s2,
        (
            "Here is our roadmap in 6 clear chapters: we open with the real business hook, "
            "design the Medallion blueprint, enforce zero-loss quality in Silver, model the "
            "Kimball Star Schema, prove live Airflow + Docker + BI execution, and finish with "
            "our key findings and live Q&A."
        ),
    )

    # =========================================================================
    # SLIDE 3: Strong Hook & Business Problem
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    h3 = _add_header(
        s3, "01 • The Hook & Problem Statement",
        "Why E-Commerce Decisions Break When Data Waits 72 Hours", 3
    )

    hook_box = _add_rect(
        s3, 0.65, 1.32, 12.03, 1.48, fill_color=NAVY_DARK, line_color=AMBER_BRIGHT,
        line_width_pt=2.0, rounded=True,
    )
    hook_txt = _add_textbox(
        s3,
        0.95,
        1.44,
        11.43,
        1.24,
        'What happens when executives set daily prices using '
        '{{gold:72-hour-old spreadsheets}}\nwhile {{coral:2% to 5% of incoming orders}} '
        'hide negative prices, corrupt dates, and unmasked customer PII?',
        font_size=19,
        bold=False,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    prob_cards = [
        _add_card(
            s3,
            0.65,
            3.08,
            3.82,
            2.92,
            BLUE,
            "1. Unlinked Data Silos",
            [
                ("Three Feeds:", "{{blue:Catalog APIs}}, competitor {{blue:web pages}}, and "
                 "{{blue:CSV exports}} sit isolated."),
                ("Manual Merges:", "Teams burn days fixing Excel joins before seeing margins."),
            ],
            title_size=17.5,
            body_size=14.5,
            space_after=12,
        ),
        _add_card(
            s3,
            4.75,
            3.08,
            3.82,
            2.92,
            RED,
            "2. Corrupted Raw Inputs",
            [
                ("Silent Poison:", "{{red:Negative prices}}, invalid dates, and {{red:Eastern "
                 "Arabic digits}} crash naive joins."),
                ("Privacy Exposure:", "Raw customer {{red:emails & phones}} lack masking."),
            ],
            title_size=17.5,
            body_size=14.5,
            space_after=12,
        ),
        _add_card(
            s3,
            8.85,
            3.08,
            3.83,
            2.92,
            AMBER,
            "3. Slow & Duplicate Loads",
            [
                ("Blind Delays:", "{{amber:72+ hour latency}} hides stockouts and margin leaks."),
                ("No Idempotency:", "Re-running failed scripts {{amber:double-counts revenue}}."),
            ],
            title_size=17.5,
            body_size=14.5,
            space_after=12,
        ),
    ]

    bridge_bar = _add_rect(
        s3, 0.65, 6.22, 12.03, 0.66, fill_color=BLUE_TINT, line_color=BLUE,
        line_width_pt=1.5, rounded=True,
    )
    bridge_txt = _add_textbox(
        s3,
        0.9,
        6.28,
        11.53,
        0.54,
        "{{navy:Story Question  →}}  How do we replace manual 72-hour chaos with "
        "{{emerald:trusted insights in under 3 minutes}}?",
        font_size=16,
        bold=False,
        color=SLATE_800,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    apply_transition(s3, "wipe_right")
    apply_animations(
        s3,
        [
            (
                "auto",
                [
                    (h3, "fade", 0, 280),
                    ([hook_box, hook_txt], "box_out", 150, 460),
                ],
            ),
            (
                "click",
                [
                    (prob_cards[0], "float_up", 0, 380),
                    (prob_cards[1], "float_up", 180, 380),
                    (prob_cards[2], "float_up", 360, 380),
                    ([bridge_bar, bridge_txt], "wipe_right", 600, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s3,
        (
            "Ask yourself: what happens when a retail team prices products using 3-day-old "
            "spreadsheets while up to 5% of orders are silently broken? [Click] Three silos "
            "never talked, dirty Arabic/English inputs corrupted KPIs, and re-runs duplicated "
            "revenue. Next: how we solved this in under 3 minutes."
        ),
    )

    # =========================================================================
    # SLIDE 4: The Architectural Solution — Medallion Blueprint
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    h4 = _add_header(
        s4, "02 • System Blueprint",
        "Medallion Architecture: From Raw Chaos to Trusted Analytics", 4
    )

    pillars = [
        (BLUE, "1. BRONZE TIER", "Raw Landing",
         [
             ("3 Sources:", "{{blue:REST API}}, Web Scraper, {{blue:10k CSV chunks}}."),
             ("Immutable:", "Stores exact {{blue:JSONB}} payloads."),
             ("Lineage:", "Stamps {{blue:_batch_id}} on every row."),
         ]),
        (AMBER, "2. SILVER TIER", "Quality & Cleansing",
         [
             ("Contracts:", "{{amber:Pydantic}} checks every row."),
             ("Sanitize:", "Bilingual text + {{amber:PII masking}}."),
             ("Zero Loss:", "Bad rows go to {{red:Silver DLQ}}."),
         ]),
        (EMERALD, "3. GOLD TIER", "Kimball Star Schema",
         [
             ("Design:", "{{emerald:fact_sales}} + 3 dimensions."),
             ("Engine:", "Tuned {{emerald:PostgreSQL 16}} B-Trees."),
             ("Idempotent:", "{{emerald:UPSERT}} gives 0% duplicates."),
         ]),
        (NAVY, "4. SERVING & OPS", "Airflow + Live BI",
         [
             ("Views:", "{{blue:4 pre-computed SQL views}}."),
             ("Portal:", "4-screen {{teal:Streamlit + Plotly}} UI."),
             ("Autopilot:", "{{navy:Airflow 2.9.2}} in Docker."),
         ]),
    ]
    pillar_groups = []
    for idx, (clr, tag, sub, items) in enumerate(pillars):
        x = 0.65 + idx * 3.09
        card = _add_rect(s4, x, 1.38, 2.76, 4.48, fill_color=WHITE, line_color=clr,
                         line_width_pt=1.8, rounded=True)
        hdr_bg = _add_rect(s4, x, 1.38, 2.76, 0.92, fill_color=clr)
        t_shp = _add_textbox(s4, x + 0.10, 1.44, 2.56, 0.42, tag, font_size=16.5, bold=True,
                             color=WHITE, align=PP_ALIGN.CENTER)
        s_shp = _add_textbox(s4, x + 0.10, 1.84, 2.56, 0.36, sub, font_size=13, bold=False,
                             color=SLATE_100, align=PP_ALIGN.CENTER)
        b_shp = _add_bullets(s4, x + 0.15, 2.48, 2.46, 3.25, items, font_size=14,
                             title_color=clr, body_color=SLATE_700, space_after=14)
        grp = [card, hdr_bg, t_shp, s_shp, b_shp]
        if idx < 3:
            arr = _add_textbox(s4, x + 2.75, 3.32, 0.35, 0.45, "➜", font_size=20, bold=True,
                               color=SLATE_500, align=PP_ALIGN.CENTER)
            grp.append(arr)
        pillar_groups.append(grp)

    take_bar = _add_rect(s4, 0.65, 6.12, 12.03, 0.76, fill_color=NAVY, line_color=SKY,
                         line_width_pt=1.4, rounded=True)
    take_txt = _add_textbox(
        s4,
        0.9,
        6.20,
        11.53,
        0.60,
        "{{sky:Golden Rule:}} Bronze never mutates raw data  •  Silver never silently drops "
        "errors  •  BI queries only clean Gold tables",
        font_size=15,
        bold=False,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    apply_transition(s4, "cover_left")
    apply_animations(
        s4,
        [
            (
                "auto",
                [
                    (h4, "fade", 0, 280),
                    (pillar_groups[0], "wipe_right", 140, 380),
                    (pillar_groups[1], "wipe_right", 360, 380),
                    (pillar_groups[2], "wipe_right", 580, 380),
                    (pillar_groups[3], "wipe_right", 800, 380),
                    ([take_bar, take_txt], "float_up", 1040, 400),
                ],
            )
        ],
    )
    _set_notes(
        s4,
        (
            "To answer that challenge, we built a clean 4-stage Medallion platform. Bronze lands "
            "raw feeds untouched; Silver validates, masks PII, and isolates errors into a DLQ; "
            "Gold serves a tuned Star Schema; and Airflow orchestrates everything in Docker. "
            "Now let's walk through Stage 1 & 2 up close."
        ),
    )

    # =========================================================================
    # SLIDE 5: Ingestion Resilience & Zero-Loss Silver Quality Gate
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    h5 = _add_header(
        s5, "03 • Ingestion & Silver Quality Gate",
        "Catching Corrupt Data Safely Before It Touches the Warehouse", 5
    )

    ext_card = _add_card(
        s5,
        0.65,
        1.35,
        4.60,
        5.50,
        BLUE,
        "Multi-Source Extractors (OOP)",
        [
            ("REST API:", "{{blue:Jittered exponential backoff}} beats HTTP 429 + mock fallback."),
            ("Web Scraper:", "{{teal:BeautifulSoup4}} + polite 1.0s delay benchmarks prices."),
            ("Streaming CSV:", "{{emerald:10,000-row chunks}} prevent OOM — handles 250K users & "
             "up to {{emerald:5M local orders}}."),
            ("Privacy & Locale:", "Normalizes {{blue:Eastern Arabic digits}} & {{emerald:masks "
             "emails/phones}} before Gold."),
        ],
        title_size=17.5,
        body_size=14.5,
        space_after=14,
    )

    gate_box = _add_rect(
        s5, 5.55, 3.10, 2.25, 1.90, fill_color=NAVY, line_color=SKY, line_width_pt=2.0,
        rounded=True,
    )
    gate_txt = _add_textbox(
        s5,
        5.65,
        3.22,
        2.05,
        1.66,
        "{{sky:Pydantic}}\n{{white:Quality Gate}}\n\n{{green:SLA Check}}\n(< 90% Aborts)",
        font_size=15.5,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    arr_mid = _add_textbox(s5, 5.23, 3.80, 0.35, 0.50, "➜", font_size=22, bold=True, color=BLUE,
                           align=PP_ALIGN.CENTER)

    pass_card = _add_card(
        s5,
        8.15,
        1.35,
        4.53,
        2.55,
        EMERALD,
        "PASSED → GOLD (97.44% Verified)",
        [
            ("Clean Orders:", "{{emerald:963 verified lines}} advance with exact {{emerald:14% "
             "Egyptian VAT}} math."),
            ("SLA Status:", "Pass rate >= 95% logs {{emerald:SUCCESS}} in audit table."),
        ],
        bg_color=EMERALD_TINT,
        title_size=16.5,
        body_size=14.5,
        space_after=10,
    )
    dlq_card = _add_card(
        s5,
        8.15,
        4.15,
        4.53,
        2.70,
        RED,
        "FAILED → SILVER DLQ (6,429 Isolated)",
        [
            ("Zero Loss:", "6,392 customer + 37 order rows saved with raw JSONB in "
             "{{red:stg_quarantine_records}}."),
            ("Root Codes:", "{{red:ERR_SCHEMA_CONTRACT}}, NEGATIVE_PRICE, INVALID_DATE."),
        ],
        bg_color=RED_TINT,
        title_size=16.5,
        body_size=14.5,
        space_after=10,
    )
    arr_up = _add_textbox(s5, 7.80, 2.40, 0.35, 0.45, "↗", font_size=22, bold=True,
                          color=EMERALD, align=PP_ALIGN.CENTER)
    arr_dn = _add_textbox(s5, 7.80, 5.15, 0.35, 0.45, "↘", font_size=22, bold=True, color=RED,
                          align=PP_ALIGN.CENTER)

    apply_transition(s5, "push_left")
    apply_animations(
        s5,
        [
            (
                "auto",
                [
                    (h5, "fade", 0, 280),
                    (ext_card, "fly_left", 150, 420),
                    ([arr_mid, gate_box, gate_txt], "box_out", 450, 400),
                ],
            ),
            (
                "click",
                [
                    ([arr_up, pass_card], "wipe_right", 0, 420),
                    ([arr_dn, dlq_card], "wipe_right", 220, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s5,
        (
            "Every source passes through our OOP extractors into Pydantic boundary contracts. "
            "CSV streaming reads 10,000 rows at a time cleanly. [Click] Valid rows (97.44%) move "
            "into Gold with PII masked and 14% VAT computed, while 6,429 invalid rows are "
            "quarantined safely into Silver DLQ—never crashing silently or losing data. Once "
            "clean, how is that data modeled for instant BI?"
        ),
    )

    # =========================================================================
    # SLIDE 6: Kimball Star Schema — Enlarged High-DPI Widescreen ERD
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    h6 = _add_header(
        s6, "04 • Data Warehouse Design (Gold Tier)",
        "Ralph Kimball Star Schema & PostgreSQL 16 Tuning", 6
    )

    erd_frame = _add_rect(s6, 0.65, 1.24, 12.03, 4.40, fill_color=WHITE, line_color=SLATE_200,
                          line_width_pt=1.5, rounded=True)
    erd_img = _add_picture_fit(s6, assets["star_schema_hd"], 0.78, 1.30, 11.77, 4.28)

    star_pills = []
    pill_specs = [
        (0.65, BLUE, "Integer Surrogate Joins",
         "Strict FKs enforce {{blue:0 orphan keys}} across 250K users & 50 items."),
        (4.75, EMERALD, "Index-Only Analytics",
         "Covering B-Tree {{emerald:INCLUDE}} & partial indexes speed up views."),
        (8.85, AMBER, "Atomic UPSERT Idempotency",
         "{{amber:ON CONFLICT DO UPDATE}} ensures {{amber:0.00% duplicates}} on re-runs."),
    ]
    for x, clr, ttl, body in pill_specs:
        p_card = _add_card(s6, x, 5.78, 3.83, 1.20, clr, ttl, [("", body)],
                           title_size=14.5, body_size=13, space_after=2)
        star_pills.append(p_card)

    apply_transition(s6, "cover_left")
    apply_animations(
        s6,
        [
            (
                "auto",
                [
                    (h6, "fade", 0, 280),
                    ([erd_frame, erd_img], "box_out", 150, 480),
                ],
            ),
            (
                "click",
                [
                    (star_pills[0], "float_up", 0, 340),
                    (star_pills[1], "float_up", 150, 340),
                    (star_pills[2], "float_up", 300, 340),
                ],
            ),
        ],
    )
    _set_notes(
        s6,
        (
            "Here is our high-resolution Star Schema in PostgreSQL 16. Central fact_sales sits "
            "connected 1-to-N via surrogate integer keys to 250,000 masked customers, 50 products, "
            "and 1,461 calendar dates. [Click] Composite covering indexes make analytical reads "
            "fast, and ON CONFLICT guarantees idempotent re-runs. Next: who runs this daily?"
        ),
    )

    # =========================================================================
    # SLIDE 7: Orchestration & Live Proof (Enlarged Airflow Graph & Logs)
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    h7 = _add_header(
        s7, "05 • Automated Orchestration (Apache Airflow 2.9.2)",
        "Live Verified Run: 7 / 7 Tasks Green in 2 Minutes 43 Seconds", 7
    )

    af_frame = _add_rect(s7, 0.65, 1.30, 8.20, 4.30, fill_color=WHITE, line_color=EMERALD,
                         line_width_pt=1.5, rounded=True)
    af_img = _add_picture_fit(s7, assets["airflow_graph"], 0.74, 1.38, 8.02, 4.14)

    af_cards = [
        _add_card(
            s7, 9.05, 1.30, 3.63, 1.32, EMERALD, "7 / 7 Tasks Success",
            [("", "Parallel Bronze extractors cut runtime to {{emerald:00:02:43}}.")],
            bg_color=EMERALD_TINT, title_size=16, body_size=14, space_after=4,
        ),
        _add_card(
            s7, 9.05, 2.78, 3.63, 1.32, BLUE, "97.44% Quality Pass",
            [("", "{{blue:6,429 invalid rows}} diverted; {{blue:963 orders}} loaded.")],
            bg_color=BLUE_TINT, title_size=16, body_size=14, space_after=4,
        ),
        _add_card(
            s7, 9.05, 4.26, 3.63, 1.34, NAVY, "TriggerRule.ALL_DONE",
            [("", "Always logs SLA audit in {{navy:pipeline_execution_audit}}.")],
            bg_color=WHITE, title_size=15.5, body_size=14, space_after=4,
        ),
    ]

    log_frame = _add_rect(s7, 0.65, 5.75, 12.03, 1.22, fill_color=WHITE, line_color=BLUE,
                          line_width_pt=1.4, rounded=True)
    log_lbl = _add_textbox(
        s7, 0.80, 5.78, 3.1, 0.28, "LIVE TASK LOG OUTPUT:", font_size=11, bold=True, color=BLUE
    )
    log_img = _add_picture_fit(s7, assets["airflow_logs"], 0.80, 6.02, 11.73, 0.88)

    apply_transition(s7, "wipe_right")
    apply_animations(
        s7,
        [
            (
                "auto",
                [
                    (h7, "fade", 0, 280),
                    ([af_frame, af_img], "float_up", 140, 440),
                ],
            ),
            (
                "click",
                [
                    (af_cards[0], "fly_right", 0, 340),
                    (af_cards[1], "fly_right", 140, 340),
                    (af_cards[2], "fly_right", 280, 340),
                    ([log_frame, log_lbl, log_img], "wipe_right", 450, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s7,
        (
            "Apache Airflow 2.9.2 runs the full pipeline automatically. You can clearly see all "
            "7 tasks green in the live Graph view—running the 3 Bronze extractors in parallel and "
            "finishing in 2 minutes 43 seconds. [Click] Below is the live Airflow task log "
            "confirming 97.44% pass rate and 6,429 quarantined records. How do we package all of "
            "this so it runs identically on any laptop?"
        ),
    )

    # =========================================================================
    # SLIDE 8: Reproducible Docker Compose Infrastructure (Full-Width Visual)
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    h8 = _add_header(
        s8, "06 • DevOps & Containerization",
        "Zero-Cloud Reproducible Stack via Docker Compose", 8
    )

    dep_frame = _add_rect(s8, 0.65, 1.30, 12.03, 3.68, fill_color=WHITE, line_color=SLATE_200,
                          line_width_pt=1.5, rounded=True)
    dep_img = _add_picture_fit(
        s8, os.path.join(DIAGRAMS_DIR, "deployment_diagram.png"), 0.78, 1.38, 11.77, 3.52
    )

    infra_cards = [
        _add_card(
            s8, 0.65, 5.14, 3.83, 1.82, BLUE, "PostgreSQL 16 (:5433)",
            [("", "Auto-runs DDLs on init; persists in {{blue:docker_postgres_data}} volume.")],
            title_size=16, body_size=14, space_after=4,
        ),
        _add_card(
            s8, 4.75, 5.14, 3.83, 1.82, EMERALD, "Airflow 2.9.2 (:8080)",
            [("", "Pinned dependencies, non-root {{emerald:UID 50000}}, & PID auto-cleanup.")],
            title_size=16, body_size=14, space_after=4,
        ),
        _add_card(
            s8, 8.85, 5.14, 3.83, 1.82, AMBER, "pgAdmin & BI (:5050 / :8501)",
            [("", "One command ({{amber:make up}}) launches DB console + {{amber:Streamlit BI}}.")],
            title_size=16, body_size=14, space_after=4,
        ),
    ]

    apply_transition(s8, "push_left")
    apply_animations(
        s8,
        [
            (
                "auto",
                [
                    (h8, "fade", 0, 280),
                    ([dep_frame, dep_img], "box_out", 140, 480),
                ],
            ),
            (
                "click",
                [
                    (infra_cards[0], "float_up", 0, 350),
                    (infra_cards[1], "float_up", 150, 350),
                    (infra_cards[2], "float_up", 300, 350),
                ],
            ),
        ],
    )
    _set_notes(
        s8,
        (
            "This full-width deployment diagram shows our 4 Docker containers plus the host BI "
            "portal. [Click] PostgreSQL 16 runs on port 5433 with persistent storage, Airflow "
            "runs hardened under non-root UID 50000, and one single make up command brings the "
            "whole platform online. Now let's look at what decision-makers actually see!"
        ),
    )

    # =========================================================================
    # SLIDE 9: Live BI Dashboard Showcase + CI Verification
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    h9 = _add_header(
        s9, "07 • Live Analytics Portal & Quality Assurance",
        "4-Screen Streamlit BI Portal + 62 / 62 CI Tests Passing", 9, dark=True
    )

    sc1_box = _add_rect(s9, 0.60, 1.32, 5.92, 4.45, fill_color=SLATE_800, line_color=SKY,
                        line_width_pt=1.5, rounded=True)
    sc1_img = _add_picture_fit(s9, assets["dash_exec"], 0.72, 1.42, 5.68, 3.86)
    sc1_cap = _add_textbox(
        s9, 0.72, 5.34, 5.68, 0.36,
        "{{sky:Screen 1:}} $1.39M Net Revenue • $5,658.91 AOV • 245 Orders",
        font_size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
    )

    sc4_box = _add_rect(s9, 6.80, 1.32, 5.92, 4.45, fill_color=SLATE_800,
                        line_color=EMERALD_BRIGHT, line_width_pt=1.5, rounded=True)
    sc4_img = _add_picture_fit(s9, assets["dash_dlq"], 6.92, 1.42, 5.68, 3.86)
    sc4_cap = _add_textbox(
        s9, 6.92, 5.34, 5.68, 0.36,
        "{{green:Screen 4:}} 13,080 DLQ Rows • Audit #4 SUCCESS (97.44%)",
        font_size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
    )

    qa_bar = _add_rect(s9, 0.60, 5.95, 12.12, 0.96, fill_color=NAVY,
                       line_color=EMERALD_BRIGHT, line_width_pt=1.5, rounded=True)
    qa_txt = _add_textbox(
        s9,
        0.85,
        6.04,
        11.62,
        0.78,
        "{{sky:Backed by 4 Gold SQL Views}} (Daily Sales, 30/60/90d Cohorts, Margin & "
        "Competitor Alerts)  •  {{green:Real-Time DB Sync Verified}}\n"
        "{{gold:GitHub Actions CI:}}  62 / 62 Tests Passing  •  90% Full Coverage (94% Core "
        "ETL)  •  0 Flake8 Errors",
        font_size=14,
        bold=False,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    apply_transition(s9, "fade")
    apply_animations(
        s9,
        [
            (
                "auto",
                [
                    (h9, "fade", 0, 280),
                    ([sc1_box, sc1_img, sc1_cap], "float_up", 150, 440),
                ],
            ),
            (
                "click",
                [
                    ([sc4_box, sc4_img, sc4_cap], "float_up", 0, 440),
                    ([qa_bar, qa_txt], "wipe_right", 220, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s9,
        (
            "These zoomed-in screens from our Streamlit BI portal pull live metrics from 4 Gold "
            "SQL views: Screen 1 shows $1.39M Net Revenue and payment mix, while [Click] Screen 4 "
            "gives data engineers complete visibility into Silver DLQ error codes and Audit #4 "
            "status—all backed by 62/62 passing tests in GitHub Actions CI."
        ),
    )

    # =========================================================================
    # SLIDE 10: Summary of Key Findings & Verified Results (Required before Closing)
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    h10 = _add_header(
        s10, "08 • Summary: Key Findings & Verified Results",
        "Measured Impact, Data Insights & Engineering Takeaways", 10
    )

    kpi_specs = [
        (0.65, BLUE, "2m 43s", "vs 72+ Hours", "End-to-end automated\nAirflow runtime (7/7)"),
        (3.75, EMERALD, "97.44%", "Quality Pass", "6,429 dirty rows caught\nsafely in Silver DLQ"),
        (6.85, TEAL, "0.00%", "Zero Defects", "0 orphans, 0 duplicates,\n0 VAT math errors"),
        (9.95, AMBER, "62 / 62", "CI Tests Green", "94% core ETL coverage\n(90% full src/ repo)"),
    ]
    kpi_groups = []
    for x, clr, val, lbl, sub in kpi_specs:
        box = _add_rect(s10, x, 1.32, 2.73, 2.40, fill_color=WHITE, line_color=clr,
                        line_width_pt=1.5, rounded=True)
        top_b = _add_rect(s10, x, 1.32, 2.73, 0.10, fill_color=clr)
        v_shp = _add_textbox(s10, x + 0.12, 1.56, 2.49, 0.72, val, font_size=36, bold=True,
                             color=clr, align=PP_ALIGN.CENTER)
        l_shp = _add_textbox(s10, x + 0.12, 2.34, 2.49, 0.38, lbl, font_size=15, bold=True,
                             color=NAVY, align=PP_ALIGN.CENTER)
        s_shp = _add_textbox(s10, x + 0.12, 2.76, 2.49, 0.78, sub, font_size=13, bold=False,
                             color=SLATE_700, align=PP_ALIGN.CENTER)
        kpi_groups.append([box, top_b, v_shp, l_shp, s_shp])

    finding_cards = [
        _add_card(
            s10, 0.65, 4.02, 5.85, 2.82, NAVY, "Key Data & Quality Findings",
            [
                ("Customer Feed Risk:", "{{red:99.4% of quarantined rows}} (6,392 of 6,429) came "
                 "from raw customer exports, proving strict boundary contracts are vital."),
                ("Multi-Chunk Fix:", "Adding {{blue:replace_batch=False}} in chunk loops prevented "
                 "subsequent CSV chunks from overwriting earlier DLQ audit rows."),
            ],
            title_size=17, body_size=14.5, space_after=12,
        ),
        _add_card(
            s10, 6.83, 4.02, 5.85, 2.82, EMERALD, "Scalability & Next Engineering Step",
            [
                ("Proven Capacity:", "{{emerald:250,000 customers}} & up to {{emerald:5M local "
                 "orders}} validated cleanly via 10K chunk streaming without container OOM."),
                ("Next Optimization:", "Replace row-level {{amber:iterrows()}} validation with "
                 "vectorized Pandas + PostgreSQL {{amber:COPY}} for 5M-row speed."),
            ],
            title_size=17, body_size=14.5, space_after=12,
        ),
    ]

    apply_transition(s10, "split_out")
    apply_animations(
        s10,
        [
            (
                "auto",
                [
                    (h10, "fade", 0, 280),
                    (kpi_groups[0], "float_up", 120, 380),
                    (kpi_groups[1], "float_up", 240, 380),
                    (kpi_groups[2], "float_up", 360, 380),
                    (kpi_groups[3], "float_up", 480, 380),
                ],
            ),
            (
                "click",
                [
                    (finding_cards[0], "fly_left", 0, 420),
                    (finding_cards[1], "fly_right", 180, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s10,
        (
            "Before we open for live Q&A, here are our key findings and verified results: "
            "we cut reporting latency from 72 hours to 2m 43s, achieved 97.44% quality pass rate, "
            "guaranteed zero orphans/duplicates/VAT errors, and passed 62/62 CI tests. [Click] "
            "Critically, 99.4% of corrupt inputs came from raw customer exports—and our chunked "
            "loader handles up to 5M local orders, with PostgreSQL COPY as our next speed upgrade."
        ),
    )

    # =========================================================================
    # SLIDE 11: Closing, Team Attribution & Live Demo Endpoints
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    _set_bg(s11, NAVY_DARK)
    logo_banner_11 = _add_rect(s11, 0, 0, 13.333, 1.18, fill_color=WHITE)
    accent_11 = _add_rect(s11, 0, 1.18, 13.333, 0.06, fill_color=EMERALD_BRIGHT)
    l11_1 = _add_picture_fit(s11, depi_logo, 0.70, 0.10, 1.60, 0.98)
    l11_2 = _add_picture_fit(s11, eyouth_logo, 5.60, 0.22, 2.10, 0.72)
    l11_3 = _add_picture_fit(s11, mcit_logo, 10.55, 0.14, 2.05, 0.88)

    end_title = _add_textbox(
        s11, 0.85, 1.62, 11.6, 0.75, "Thank You — Ready for Live Demo & Questions",
        font_size=34, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
    )
    end_sub = _add_textbox(
        s11, 1.2, 2.40, 10.9, 0.45,
        "E-Commerce Data Integration & Analytics Pipeline  •  DEPI Capstone 2026",
        font_size=16, bold=False, color=SKY, align=PP_ALIGN.CENTER,
    )

    c_left = _add_rect(s11, 0.85, 3.15, 5.65, 3.45, fill_color=NAVY, line_color=BLUE,
                       line_width_pt=1.5, rounded=True)
    cl_hdr = _add_textbox(s11, 1.15, 3.35, 5.05, 0.40, "TEAM & SUPERVISION", font_size=15,
                          bold=True, color=AMBER_BRIGHT)
    cl_body = _add_bullets(
        s11, 1.15, 3.88, 5.15, 2.50,
        [
            ("Team:", "{{white:Bola Gehad Sarofim}} & {{white:Mohammed Ali Abubaker}}"),
            ("Mentor & Supervisor:", "{{green:Atta Mohammed}}"),
            ("GitHub:", "github.com/BolaGehad/Depi-Graduation-Project"),
        ],
        font_size=14.5, title_color=SKY, body_color=SLATE_200, space_after=15,
    )

    c_right = _add_rect(s11, 6.83, 3.15, 5.65, 3.45, fill_color=NAVY,
                        line_color=EMERALD_BRIGHT, line_width_pt=1.5, rounded=True)
    cr_hdr = _add_textbox(s11, 7.13, 3.35, 5.05, 0.40, "LIVE DEMO ENDPOINTS", font_size=15,
                          bold=True, color=EMERALD_BRIGHT)
    cr_body = _add_bullets(
        s11, 7.13, 3.88, 5.05, 2.50,
        [
            ("Airflow UI:", "http://localhost:8080  {{green:(7/7 Green)}}"),
            ("Streamlit BI:", "http://localhost:8501  {{sky:(4 Live Screens)}}"),
            ("PostgreSQL DW:", "localhost:5433  •  pgAdmin :5050"),
        ],
        font_size=15.5, title_color=AMBER_BRIGHT, body_color=WHITE, space_after=14,
    )

    apply_transition(s11, "fade")
    apply_animations(
        s11,
        [
            (
                "auto",
                [
                    ([logo_banner_11, accent_11, l11_1, l11_2, l11_3], "wipe_down", 50, 400),
                    (end_title, "float_up", 250, 460),
                    (end_sub, "fade", 480, 380),
                    ([c_left, cl_hdr, cl_body], "fly_left", 680, 440),
                    ([c_right, cr_hdr, cr_body], "fly_right", 850, 440),
                ],
            )
        ],
    )
    _set_notes(
        s11,
        (
            "Thank you very much, Mentor Atta Mohammed and evaluation committee. Our Docker stack "
            "and live Streamlit BI portal are ready to demonstrate live right now. We welcome "
            "your questions."
        ),
    )

    os.makedirs(os.path.dirname(OUTPUT_PPTX), exist_ok=True)
    prs.save(OUTPUT_PPTX)
    print(f"[SUCCESS] Generated presentation: {OUTPUT_PPTX} ({len(prs.slides)} slides)")
    return OUTPUT_PPTX


if __name__ == "__main__":
    build_presentation()
