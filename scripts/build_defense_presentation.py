"""
scripts/build_defense_presentation.py
-------------------------------------
Builds the executive DEPI Capstone Graduation Defense PowerPoint presentation (.pptx)
with native OpenXML slide transitions, staggered entrance animations, official logos,
verified architecture diagrams, live execution screenshots, and speaker notes.
"""

import os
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

# Widescreen 16:9 Canvas
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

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

FONT_FAMILY = "Calibri"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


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


def _add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: int = 14,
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
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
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
    font_size: int = 13,
    title_color: RGBColor = NAVY,
    body_color: RGBColor = SLATE_700,
    space_after: int = 8,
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
        p.line_spacing = 1.18
        if lead:
            r1 = p.add_run()
            r1.text = f"{lead} "
            r1.font.name = FONT_FAMILY
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = title_color
        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_FAMILY
        r2.font.size = Pt(font_size)
        r2.font.bold = False
        r2.font.color.rgb = body_color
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
    total_slides: int = 15,
    dark: bool = False,
) -> List:
    shapes = []
    if dark:
        _set_bg(slide, NAVY_DARK)
        bar = _add_rect(slide, 0, 0, 13.333, 0.08, fill_color=SKY)
        k_shp = _add_textbox(
            slide, 0.65, 0.28, 8.0, 0.3, kicker.upper(), font_size=10, bold=True, color=SKY
        )
        t_shp = _add_textbox(
            slide, 0.65, 0.52, 11.5, 0.55, title, font_size=24, bold=True, color=WHITE
        )
        rule = _add_rect(slide, 0.65, 1.12, 12.03, 0.02, fill_color=SLATE_700)
        ftr = _add_textbox(
            slide,
            0.65,
            7.08,
            12.03,
            0.3,
            f"MCIT • DEPI • EYouth  |  Data Engineering Capstone   •   "
            f"{slide_num} / {total_slides}",
            font_size=9,
            bold=False,
            color=SLATE_500,
            align=PP_ALIGN.RIGHT,
        )
    else:
        _set_bg(slide, LIGHT_BG)
        bar = _add_rect(slide, 0, 0, 13.333, 0.08, fill_color=NAVY)
        k_shp = _add_textbox(
            slide, 0.65, 0.25, 8.0, 0.28, kicker.upper(), font_size=10, bold=True, color=BLUE
        )
        t_shp = _add_textbox(
            slide, 0.65, 0.48, 11.5, 0.52, title, font_size=24, bold=True, color=NAVY
        )
        rule = _add_rect(slide, 0.65, 1.06, 12.03, 0.025, fill_color=SLATE_200)
        ftr = _add_textbox(
            slide,
            0.65,
            7.10,
            12.03,
            0.28,
            f"E-Commerce Data Integration & Analytics Pipeline   |   {slide_num} / {total_slides}",
            font_size=9,
            bold=False,
            color=SLATE_500,
            align=PP_ALIGN.RIGHT,
        )
    shapes.extend([bar, k_shp, t_shp, rule, ftr])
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
    title_size: int = 14,
    body_size: int = 11,
) -> List:
    card = _add_rect(
        slide,
        left,
        top,
        width,
        height,
        fill_color=bg_color,
        line_color=SLATE_200,
        line_width_pt=1.0,
        rounded=True,
    )
    accent = _add_rect(slide, left, top + 0.08, 0.07, height - 0.16, fill_color=accent_color)
    t_shp = _add_textbox(
        slide,
        left + 0.18,
        top + 0.12,
        width - 0.28,
        0.34,
        title,
        font_size=title_size,
        bold=True,
        color=NAVY,
    )
    b_shp = _add_bullets(
        slide,
        left + 0.18,
        top + 0.48,
        width - 0.28,
        height - 0.56,
        body_items,
        font_size=body_size,
        title_color=accent_color,
        body_color=SLATE_700,
        space_after=5,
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
    for tag in ("transition",):
        existing = sld.find(f"{{{P_NS}}}{tag}")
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
    """
    Injects staggered PowerPoint entrance animations into slide._element.

    beats: List of (trigger_mode, items)
      - trigger_mode: 'auto' (runs immediately on slide entry) or 'click' (starts on click)
      - items: List of (shape_or_list, style, delay_ms_within_beat, dur_ms)
    """
    sld = slide._element
    existing = sld.find(f"{{{P_NS}}}timing")
    if existing is not None:
        sld.remove(existing)

    counter = [2]  # 1=tmRoot, 2=mainSeq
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
            targets = _flatten(target)
            for shp in targets:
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
# Slide Builders (15 Executive Defense Slides)
# ---------------------------------------------------------------------------
def build_presentation() -> str:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank_layout = prs.slide_layouts[6]

    depi_logo = os.path.join(LOGOS_DIR, "depi_logo.png")
    eyouth_logo = "/tmp/eyouth_logo_hi.png"
    mcit_logo = os.path.join(LOGOS_DIR, "mcit_logo.png")

    # =========================================================================
    # SLIDE 1: Official Cover Slide
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    _set_bg(s1, NAVY_DARK)
    logo_banner = _add_rect(s1, 0, 0, 13.333, 1.38, fill_color=WHITE)
    accent_strip = _add_rect(s1, 0, 1.38, 13.333, 0.07, fill_color=AMBER_BRIGHT)
    l_depi = _add_picture_fit(s1, depi_logo, 0.65, 0.14, 1.8, 1.1)
    l_eyouth = _add_picture_fit(s1, eyouth_logo, 5.45, 0.28, 2.4, 0.8)
    l_mcit = _add_picture_fit(s1, mcit_logo, 10.35, 0.18, 2.3, 1.0)

    kicker_1 = _add_textbox(
        s1,
        0.9,
        1.85,
        11.5,
        0.35,
        "MINISTRY OF COMMUNICATIONS & INFORMATION TECHNOLOGY  •  DEPI  •  EYOUTH",
        font_size=11,
        bold=True,
        color=SKY,
        align=PP_ALIGN.CENTER,
    )
    ar_sub = _add_textbox(
        s1,
        0.9,
        2.18,
        11.5,
        0.42,
        "وزارة الاتصالات وتكنولوجيا المعلومات – مبادرة رواد مصر الرقمية  |  مسار هندسة البيانات",
        font_size=14,
        bold=True,
        color=AMBER_BRIGHT,
        align=PP_ALIGN.CENTER,
    )
    title_1 = _add_textbox(
        s1,
        0.85,
        2.82,
        11.6,
        1.25,
        "E-Commerce Data Integration & Analytics Pipeline",
        font_size=40,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
    )
    sub_1 = _add_textbox(
        s1,
        1.2,
        4.05,
        10.9,
        0.65,
        "Medallion Architecture (Bronze → Silver → Gold), Ralph Kimball Star Schema, "
        "Automated Pydantic Quality Gates, Apache Airflow 2.9 & Interactive Streamlit BI",
        font_size=16,
        bold=False,
        color=SLATE_200,
        align=PP_ALIGN.CENTER,
    )
    rule_1 = _add_rect(s1, 4.4, 4.82, 4.53, 0.04, fill_color=EMERALD_BRIGHT)

    badge_1 = _add_rect(
        s1,
        1.5,
        5.18,
        10.33,
        1.45,
        fill_color=NAVY,
        line_color=BLUE,
        line_width_pt=1.2,
        rounded=True,
    )
    meta_l = _add_textbox(
        s1,
        1.75,
        5.28,
        5.55,
        1.25,
        (
            "Team: 1. Bola Gehad Sarofim  |  2. Mohammed Ali Abubaker\n"
            "Track: Data Engineering Capstone (DEPI 2026)\n"
            "GitHub: github.com/BolaGehad/Depi-Graduation-Project"
        ),
        font_size=12,
        bold=False,
        color=WHITE,
    )
    meta_r = _add_textbox(
        s1,
        7.35,
        5.28,
        4.25,
        1.25,
        (
            "Stack: Python 3.11 • PostgreSQL 16 • Airflow 2.9.2 • Docker\n"
            "Verified: 62/62 CI Tests Passing • 94% ETL Coverage\n"
            "Delivery: December 2026  |  Defense Ready"
        ),
        font_size=13,
        bold=False,
        color=EMERALD_BRIGHT,
        align=PP_ALIGN.RIGHT,
    )
    apply_transition(s1, "fade")
    apply_animations(
        s1,
        [
            (
                "auto",
                [
                    ([logo_banner, accent_strip, l_depi, l_eyouth, l_mcit], "wipe_down", 50, 450),
                    ([kicker_1, ar_sub], "fade", 250, 400),
                    (title_1, "float_up", 450, 500),
                    (sub_1, "fade", 680, 450),
                    (rule_1, "wipe_right", 850, 400),
                    ([badge_1, meta_l, meta_r], "float_up", 1000, 450),
                ],
            ),
        ],
    )
    _set_notes(
        s1,
        (
            "Welcome committee members and mentors to our DEPI Data Engineering Capstone Defense. "
            "We present the E-Commerce Data Integration & Analytics Pipeline: a containerized "
            "Medallion data platform"
            "orchestrated with Apache Airflow 2.9.2, PostgreSQL 16 Kimball Star Schema, "
            "Pydantic Quality Gates, and a live Streamlit BI portal."
        ),
    )

    # =========================================================================
    # SLIDE 2: Business Problem & Operational Pain Points
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    h2 = _add_header(
        s2, "01 • Problem Statement", "Fragmented E-Commerce Data & Operational Latency", 2
    )

    p_cards = [
        _add_card(
            s2,
            0.65,
            1.35,
            3.8,
            2.55,
            BLUE,
            "1. Multi-Source Data Silos",
            [
                (
                    "Three Unlinked Channels:",
                    "Catalog APIs, competitor web pages, and bulk customer/order CSV exports "
                    "operate independently.",
                ),
                (
                    "Manual Reconciliation:",
                    "Analysts relied on ad-hoc spreadsheets before answering basic margin "
                    "questions.",
                ),
            ],
        ),
        _add_card(
            s2,
            4.75,
            1.35,
            3.8,
            2.55,
            RED,
            "2. Corrupted Raw Inputs (2%–5%)",
            [
                (
                    "Dirty Operational Feeds:",
                    "Negative prices, zero/negative quantities, invalid dates, and null keys "
                    "enter raw exports.",
                ),
                (
                    "Bilingual Variance:",
                    "Mixed Arabic/English text and Eastern numerals break naive joins.",
                ),
            ],
        ),
        _add_card(
            s2,
            0.65,
            4.2,
            3.8,
            2.55,
            AMBER,
            "3. 72+ Hour Reporting Latency",
            [
                (
                    "Slow Decision Loops:",
                    "Executive revenue, GMV, and stockouts arrived days too late for commercial "
                    "action.",
                ),
                (
                    "No Incremental Guarantees:",
                    "Re-running failed scripts caused duplicate revenue inflation.",
                ),
            ],
        ),
        _add_card(
            s2,
            4.75,
            4.2,
            3.8,
            2.55,
            TEAL,
            "4. Zero Observability & PII Risk",
            [
                (
                    "Silent Failures:",
                    "Bad rows either crashed batch jobs or silently poisoned downstream KPIs.",
                ),
                (
                    "Privacy Exposure:",
                    "Raw customer emails and phone numbers lacked masking before analytics.",
                ),
            ],
        ),
    ]

    impact_panel = _add_rect(
        s2, 8.85, 1.35, 3.83, 5.4, fill_color=NAVY, line_color=BLUE, line_width_pt=1.2, rounded=True
    )
    imp_hdr = _add_textbox(
        s2, 9.1, 1.55, 3.35, 0.45, "OUR ARCHITECTURAL SHIFT", font_size=14, bold=True, color=SKY
    )
    imp_items = _add_bullets(
        s2,
        9.1,
        2.15,
        3.35,
        4.3,
        [
            ("Before:", "72h manual Excel joins, silent failures, duplicate rows, unmasked PII."),
            (
                "After:",
                "Automated Airflow Medallion pipeline running in < 3 minutes on verified sample.",
            ),
            (
                "Quality:",
                "Strict Pydantic contracts divert every invalid row to Silver DLQ with error "
                "codes.",
            ),
            ("Trust:", "Idempotent Star Schema + live SQL verification & SLA audit logging."),
        ],
        font_size=12.5,
        title_color=EMERALD_BRIGHT,
        body_color=SLATE_200,
        space_after=14,
    )
    apply_transition(s2, "push_left")
    apply_animations(
        s2,
        [
            (
                "auto",
                [
                    (h2, "fade", 0, 300),
                    (p_cards[0], "float_up", 150, 400),
                    (p_cards[1], "float_up", 300, 400),
                    (p_cards[2], "float_up", 450, 400),
                    (p_cards[3], "float_up", 600, 400),
                ],
            ),
            (
                "click",
                [
                    ([impact_panel, imp_hdr, imp_items], "fly_right", 0, 450),
                ],
            ),
        ],
    )
    _set_notes(
        s2,
        (
            "Let us begin with the business problem. Modern retail platforms ingest data from "
            "APIs, competitor sites, and CSV exports."
            "About 2% to 5% of raw records contain defects like negative prices or broken "
            "dates, while traditional reporting took over 72 hours."
            "[Click] Our platform replaces manual silos with an automated Medallion pipeline "
            "that isolates bad records safely and serves clean analytics in minutes."
        ),
    )

    # =========================================================================
    # SLIDE 3: Engineering Objectives & Verified SLA Metrics
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    h3 = _add_header(
        s3, "02 • SMART Objectives", "Measurable Engineering Targets — Exceeded & Verified", 3
    )

    kpi_specs = [
        (0.65, BLUE, "< 3 min", "End-to-End Runtime", "Target SLA < 10 min\n(down from 72+ hours)"),
        (
            3.75,
            EMERALD,
            "97.44%",
            "Verified Quality Pass",
            "Target SLA >= 95.0%\n(90% hard circuit breaker)",
        ),
        (
            6.85,
            TEAL,
            "62 / 62",
            "Automated CI Tests",
            "90% full src/ coverage\n(94% core ETL coverage)",
        ),
        (
            9.95,
            AMBER,
            "0.00%",
            "Duplicates & Errors",
            "0 orphans, 0 VAT errors\nIdempotent UPSERTs",
        ),
    ]
    kpi_groups = []
    for x, clr, val, lbl, sub in kpi_specs:
        box = _add_rect(
            s3, x, 1.35, 2.73, 2.35, fill_color=WHITE, line_color=SLATE_200, rounded=True
        )
        top_b = _add_rect(s3, x, 1.35, 2.73, 0.10, fill_color=clr)
        v_shp = _add_textbox(
            s3,
            x + 0.15,
            1.65,
            2.43,
            0.72,
            val,
            font_size=34,
            bold=True,
            color=clr,
            align=PP_ALIGN.CENTER,
        )
        l_shp = _add_textbox(
            s3,
            x + 0.15,
            2.42,
            2.43,
            0.35,
            lbl,
            font_size=13,
            bold=True,
            color=NAVY,
            align=PP_ALIGN.CENTER,
        )
        s_shp = _add_textbox(
            s3,
            x + 0.15,
            2.82,
            2.43,
            0.72,
            sub,
            font_size=10.5,
            bold=False,
            color=SLATE_500,
            align=PP_ALIGN.CENTER,
        )
        kpi_groups.append([box, top_b, v_shp, l_shp, s_shp])

    pillar_cards = [
        _add_card(
            s3,
            0.65,
            4.05,
            5.85,
            2.65,
            NAVY,
            "Data Engineering & Governance Objectives",
            [
                (
                    "Multi-Source Automation:",
                    "Unified API, BeautifulSoup scraper, and chunked CSV ingestion under "
                    "Airflow 2.9.",
                ),
                (
                    "Audit & Quarantine:",
                    "100% of malformed rows captured with raw JSONB & reason code in Silver DLQ.",
                ),
                (
                    "Privacy First:",
                    "Automated PII masking (email/phone) and Eastern numeral normalization "
                    "before Gold.",
                ),
            ],
            body_size=11.5,
        ),
        _add_card(
            s3,
            6.83,
            4.05,
            5.85,
            2.65,
            EMERALD,
            "Dimensional Analytics & DevOps Objectives",
            [
                (
                    "Kimball Star Schema:",
                    "Conformed dim_customer, dim_product, dim_date & fact_sales in PostgreSQL 16.",
                ),
                (
                    "Interactive BI Portal:",
                    "4-screen dark-theme Streamlit & Plotly portal connected live to Gold SQL "
                    "views.",
                ),
                (
                    "Zero-Drift CI/CD:",
                    "Reproducible Docker Compose stack + GitHub Actions running live Postgres CI.",
                ),
            ],
            body_size=11.5,
        ),
    ]
    apply_transition(s3, "wipe_right")
    apply_animations(
        s3,
        [
            (
                "auto",
                [
                    (h3, "fade", 0, 300),
                    (kpi_groups[0], "float_up", 150, 400),
                    (kpi_groups[1], "float_up", 320, 400),
                    (kpi_groups[2], "float_up", 490, 400),
                    (kpi_groups[3], "float_up", 660, 400),
                ],
            ),
            (
                "click",
                [
                    (pillar_cards[0], "fly_left", 0, 420),
                    (pillar_cards[1], "fly_right", 180, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s3,
        (
            "Here are our quantitative engineering targets and verified results: "
            "End-to-end demo runtime under 3 minutes vs 72 hours manually; 97.44% quality pass "
            "rate;"
            "62/62 automated tests passing in GitHub CI; and 0.00% duplicate or orphan records. "
            "[Click] Every objective spans both rigorous data governance and reproducible DevOps."
        ),
    )

    # =========================================================================
    # SLIDE 4: Medallion Architecture Blueprint + Animated Flow
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    h4 = _add_header(
        s4, "03 • System Architecture", "Medallion Architecture: Bronze → Silver → Gold → BI", 4
    )

    tiers = [
        (
            BLUE,
            "1. INGESTION TIER (src/extraction/)",
            "FakeStore REST API • Books Web Scraper • Customers & Orders CSVs (10k chunks)",
        ),
        (
            AMBER,
            "2. BRONZE TIER (bronze.*)",
            "Immutable raw landing tables + JSONB payloads tagged with _batch_id & _ingested_at",
        ),
        (
            EMERALD,
            "3. SILVER QUALITY GATE & DLQ (silver.*)",
            "Pydantic Contract checks: valid rows cleansed; invalid rows isolated in "
            "stg_quarantine_records",
        ),
        (
            NAVY,
            "4. GOLD STAR SCHEMA (gold.*)",
            "dim_customer (250k) • dim_product (50) • dim_date (1,461) • fact_sales • "
            "pipeline_execution_audit",
        ),
        (
            TEAL,
            "5. SERVING & BI TIER (sql/views/ + app.py)",
            "4 analytical SQL views + interactive 4-screen Streamlit & Plotly dashboard",
        ),
    ]
    tier_shapes = []
    for idx, (clr, hdr_t, desc_t) in enumerate(tiers):
        y = 1.32 + idx * 1.12
        box = _add_rect(
            s4,
            0.65,
            y,
            5.75,
            0.92,
            fill_color=WHITE,
            line_color=clr,
            line_width_pt=1.5,
            rounded=True,
        )
        pill = _add_rect(s4, 0.65, y + 0.08, 0.10, 0.76, fill_color=clr)
        t1 = _add_textbox(s4, 0.88, y + 0.06, 5.4, 0.3, hdr_t, font_size=12, bold=True, color=clr)
        t2 = _add_textbox(
            s4, 0.88, y + 0.36, 5.4, 0.5, desc_t, font_size=10.5, bold=False, color=SLATE_700
        )
        tier_shapes.append([box, pill, t1, t2])
        if idx < len(tiers) - 1:
            arr = _add_rect(s4, 3.45, y + 0.93, 0.14, 0.18, fill_color=SLATE_500)
            tier_shapes[-1].append(arr)

    diag_frame = _add_rect(
        s4, 6.65, 1.32, 6.03, 5.42, fill_color=WHITE, line_color=SLATE_200, rounded=True
    )
    diag_4 = _add_picture_fit(
        s4, os.path.join(DIAGRAMS_DIR, "high_level_architecture.png"), 6.78, 1.45, 5.77, 4.85
    )
    diag_cap = _add_textbox(
        s4,
        6.78,
        6.35,
        5.77,
        0.32,
        "Figure 3.1: Verified High-Level System & Medallion Architecture",
        font_size=10,
        bold=True,
        color=SLATE_500,
        align=PP_ALIGN.CENTER,
    )
    apply_transition(s4, "cover_left")
    apply_animations(
        s4,
        [
            (
                "auto",
                [
                    (h4, "fade", 0, 300),
                    (tier_shapes[0], "wipe_right", 120, 360),
                    (tier_shapes[1], "wipe_right", 320, 360),
                    (tier_shapes[2], "wipe_right", 520, 360),
                    (tier_shapes[3], "wipe_right", 720, 360),
                    (tier_shapes[4], "wipe_right", 920, 360),
                ],
            ),
            (
                "click",
                [
                    ([diag_frame, diag_4, diag_cap], "box_out", 0, 500),
                ],
            ),
        ],
    )
    _set_notes(
        s4,
        (
            "Slide 4 shows the 5-tier Medallion Architecture. Data flows sequentially from our "
            "3 sources into Bronze raw staging,"
            "through the Silver Pydantic Quality Gate where defective records are quarantined, "
            "into the Gold Kimball Star Schema,"
            "and finally out to our SQL views and Streamlit dashboard. [Click] On the right is "
            "our formal high-level architecture diagram."
        ),
    )

    # =========================================================================
    # SLIDE 5: Multi-Source Ingestion Engine
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    h5 = _add_header(
        s5,
        "04 • Extraction Layer (src/extraction/)",
        "Modular, Resilient & Memory-Bounded Ingestion",
        5,
    )

    ext_cards = [
        _add_card(
            s5,
            0.65,
            1.38,
            3.85,
            4.15,
            BLUE,
            "RestApiExtractor (REST API)",
            [
                ("Source:", "FakeStore Catalog API + offline JSON fixture fallback (50 items)."),
                (
                    "Retry Policy:",
                    "HTTP 429 & timeout protection via jittered exponential backoff: 2^attempt "
                    "+ U(0.1, 1.0).",
                ),
                ("Bronze Target:", "bronze.stg_api_products_raw (JSONB payload preservation)."),
            ],
            bg_color=WHITE,
            title_size=15,
            body_size=12,
        ),
        _add_card(
            s5,
            4.74,
            1.38,
            3.85,
            4.15,
            TEAL,
            "WebScraperExtractor (Scraper)",
            [
                ("Source:", "books.toscrape.com parsed via BeautifulSoup4 + CSS selectors."),
                (
                    "Ethical Crawling:",
                    "Polite 1.0s rate-limit delay, custom User-Agent, offline HTML fallback.",
                ),
                (
                    "Bronze Target:",
                    "bronze.stg_scraped_prices_raw for competitor margin benchmarking.",
                ),
            ],
            bg_color=WHITE,
            title_size=15,
            body_size=12,
        ),
        _add_card(
            s5,
            8.83,
            1.38,
            3.85,
            4.15,
            EMERALD,
            "CsvExtractor (Streaming Files)",
            [
                (
                    "Datasets:",
                    "250,000 customers + up to 5,000,000 generated orders locally (1,000-row "
                    "fast verification set active in .env).",
                ),
                ("Chunked Generator:", "chunksize=10,000 prevents container OOM crashes."),
                (
                    "Bronze Target:",
                    "bronze.stg_customer_orders_raw with multi-chunk batch retention.",
                ),
            ],
            bg_color=WHITE,
            title_size=15,
            body_size=12,
        ),
    ]
    oop_bar = _add_rect(s5, 0.65, 5.82, 12.03, 0.95, fill_color=NAVY, line_color=BLUE, rounded=True)
    oop_txt = _add_textbox(
        s5,
        0.9,
        5.95,
        11.55,
        0.7,
        "BaseExtractor Abstract Interface: Enforces uniform extract() contract, injects "
        "_batch_id & _ingested_at lineage stamps,"
        "and logs structured runtime telemetry via _DynamicStdoutHandler.",
        font_size=13,
        bold=False,
        color=WHITE,
        valign=MSO_ANCHOR.MIDDLE,
    )
    apply_transition(s5, "push_left")
    apply_animations(
        s5,
        [
            (
                "auto",
                [
                    (h5, "fade", 0, 300),
                    (ext_cards[0], "float_up", 180, 420),
                    (ext_cards[1], "float_up", 380, 420),
                    (ext_cards[2], "float_up", 580, 420),
                ],
            ),
            (
                "click",
                [
                    ([oop_bar, oop_txt], "wipe_right", 0, 450),
                ],
            ),
        ],
    )
    _set_notes(
        s5,
        (
            "In src/extraction, all three extractors inherit from an abstract BaseExtractor. "
            "RestApiExtractor handles HTTP 429 rate limits with jittered backoff; "
            "WebScraperExtractor uses BeautifulSoup with polite delays;"
            "and CsvExtractor uses a 10,000-row streaming chunk generator capable of handling "
            "250,000 customers and 5M orders safely."
            "[Click] Every extracted record receives _batch_id and _ingested_at timestamps for "
            "full lineage."
        ),
    )

    # =========================================================================
    # SLIDE 6: Data Quality Gate & Dead-Letter Queue (Silver Tier)
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    h6 = _add_header(
        s6, "05 • Data Quality & Silver DLQ", "Pydantic Schema Contracts & Zero-Loss Quarantine", 6
    )

    in_box = _add_card(
        s6,
        0.65,
        1.4,
        3.3,
        5.3,
        BLUE,
        "Boundary Contracts",
        [
            (
                "RawOrderContract:",
                "Checks unit_price >= 0, quantity > 0, 0 <= discount <= 1, valid timestamps, "
                "non-null IDs.",
            ),
            (
                "RawCustomerContract:",
                "Validates non-empty customer_id, names, email syntax, Egyptian phone patterns.",
            ),
            ("RawProductContract:", "Enforces positive product prices and category structure."),
        ],
        bg_color=BLUE_TINT,
        title_size=15,
        body_size=11.5,
    )

    gate_box = _add_rect(
        s6, 4.3, 2.75, 2.4, 1.55, fill_color=NAVY, line_color=SKY, line_width_pt=1.8, rounded=True
    )
    gate_txt = _add_textbox(
        s6,
        4.4,
        2.95,
        2.2,
        1.15,
        "DataQualityGate\n\nValidates Chunk\n& Tracks SLA",
        font_size=14,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    arr_in = _add_rect(s6, 3.98, 3.45, 0.28, 0.14, fill_color=BLUE)

    pass_card = _add_card(
        s6,
        7.25,
        1.4,
        5.43,
        2.3,
        EMERALD,
        "PASSED RECORDS → GOLD WAREHOUSE (97.44% Verified)",
        [
            (
                "Clean Orders & Customers:",
                "963 valid order lines and clean customer dimensions proceed to "
                "StarSchemaTransformer.",
            ),
            ("SLA Threshold:", "Pass rate >= 95% logs SUCCESS; 90%–95% triggers WARNING."),
        ],
        bg_color=EMERALD_TINT,
        title_size=14,
        body_size=11.5,
    )
    dlq_card = _add_card(
        s6,
        7.25,
        4.05,
        5.43,
        2.65,
        RED,
        "QUARANTINED RECORDS → SILVER DLQ (6,429 Isolated)",
        [
            (
                "Zero Data Loss:",
                "6,392 customer + 37 order malformed records stored in "
                "silver.stg_quarantine_records across chunks.",
            ),
            (
                "Diagnostic Codes:",
                "ERR_SCHEMA_CONTRACT, ERR_NEGATIVE_PRICE, ERR_INVALID_DATE, ERR_NULL_PK, "
                "ERR_INVALID_QUANTITY, ERR_DISCOUNT_OUT_OF_BOUNDS.",
            ),
            (
                "Circuit Breaker:",
                "Drops < 90% pass rate? Aborts Gold load and writes FAILED audit row.",
            ),
        ],
        bg_color=RED_TINT,
        title_size=14,
        body_size=11,
    )
    arr_up = _add_rect(s6, 6.75, 2.55, 0.45, 0.14, fill_color=EMERALD)
    arr_dn = _add_rect(s6, 6.75, 4.65, 0.45, 0.14, fill_color=RED)

    apply_transition(s6, "wipe_right")
    apply_animations(
        s6,
        [
            (
                "auto",
                [
                    (h6, "fade", 0, 300),
                    (in_box, "fly_left", 150, 420),
                    ([arr_in, gate_box, gate_txt], "box_out", 450, 400),
                ],
            ),
            (
                "click",
                [
                    ([arr_up, pass_card], "wipe_right", 0, 450),
                    ([arr_dn, dlq_card], "wipe_right", 220, 450),
                ],
            ),
        ],
    )
    _set_notes(
        s6,
        (
            "Data Quality is enforced before any record reaches Gold. Incoming chunks pass "
            "through Pydantic contracts."
            "[Click] Valid records (97.44% in our verified run) advance to Gold, while 6,429 "
            "defective rows are isolated into silver.stg_quarantine_records"
            "preserving raw JSONB payloads and exact error codes. If pass rate falls below 90%, "
            "the circuit breaker aborts the load cleanly."
        ),
    )

    # =========================================================================
    # SLIDE 7: Cleansing, Bilingual Normalization & PII Governance
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    h7 = _add_header(
        s7,
        "06 • Transformation & Security (src/transformation/)",
        "Data Cleansing, PII Masking & OOP Architecture",
        7,
    )

    t_cards = [
        _add_card(
            s7,
            0.65,
            1.32,
            5.75,
            1.65,
            TEAL,
            "1. Bilingual Normalization (DataCleaner)",
            [
                (
                    "Arabic & English Sanitization:",
                    "Strips formatting artifacts, normalizes Unicode, converts Eastern Arabic "
                    "numerals (٠١٢٣ → 0123).",
                ),
                (
                    "Missing-Column Guards:",
                    "Safely handles omitted optional fields without runtime exceptions.",
                ),
            ],
            body_size=11,
        ),
        _add_card(
            s7,
            0.65,
            3.12,
            5.75,
            1.65,
            BLUE,
            "2. PII Masking & Privacy Compliance",
            [
                (
                    "Email & Phone Anonymization:",
                    "Masks sensitive customer email addresses and phone numbers prior to Gold "
                    "warehouse persistence.",
                ),
                (
                    "Deduplication:",
                    "Removes exact duplicate customer/order business keys deterministically.",
                ),
            ],
            body_size=11,
        ),
        _add_card(
            s7,
            0.65,
            4.92,
            5.75,
            1.85,
            AMBER,
            "3. Financial Derivation & Integrity",
            [
                (
                    "Line-Item Revenue Formulas:",
                    "gross_amount = qty × unit_price; discount_amount capped; tax_amount = 14% "
                    "Egyptian VAT.",
                ),
                (
                    "Strict Assertions:",
                    "Rejects orphan foreign keys and negative net_revenue before warehouse load.",
                ),
            ],
            body_size=11,
        ),
    ]
    cls_frame = _add_rect(
        s7, 6.65, 1.32, 6.03, 5.45, fill_color=WHITE, line_color=SLATE_200, rounded=True
    )
    cls_img = _add_picture_fit(
        s7, os.path.join(DIAGRAMS_DIR, "class_diagram.png"), 6.78, 1.45, 5.77, 4.9
    )
    cls_cap = _add_textbox(
        s7,
        6.78,
        6.38,
        5.77,
        0.3,
        "Figure 5.7: Modular ETL OOP Class Architecture",
        font_size=10,
        bold=True,
        color=SLATE_500,
        align=PP_ALIGN.CENTER,
    )
    apply_transition(s7, "push_left")
    apply_animations(
        s7,
        [
            (
                "auto",
                [
                    (h7, "fade", 0, 300),
                    (t_cards[0], "float_up", 150, 400),
                    (t_cards[1], "float_up", 350, 400),
                    (t_cards[2], "float_up", 550, 400),
                ],
            ),
            (
                "click",
                [
                    ([cls_frame, cls_img, cls_cap], "box_out", 0, 480),
                ],
            ),
        ],
    )
    _set_notes(
        s7,
        (
            "DataCleaner standardizes bilingual Arabic and English inputs, converts Eastern "
            "Arabic numerals, deduplicates keys,"
            "and applies PII masking to customer emails and phones before loading Gold. "
            "StarSchemaTransformer enforces 14% VAT calculations"
            "and rejects orphan keys. [Click] On the right is the OOP class hierarchy "
            "connecting extractors, quality gate, transformers, and loader."
        ),
    )

    # =========================================================================
    # SLIDE 8: Kimball Star Schema & PostgreSQL 16 Physical Design
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    h8 = _add_header(
        s8,
        "07 • Dimensional Warehouse (gold.*)",
        "Ralph Kimball Star Schema & PostgreSQL 16 Tuning",
        8,
    )

    erd_frame = _add_rect(
        s8, 0.65, 1.32, 6.25, 5.45, fill_color=WHITE, line_color=SLATE_200, rounded=True
    )
    erd_img = _add_picture_fit(
        s8, os.path.join(DIAGRAMS_DIR, "er_star_schema.png"), 0.78, 1.45, 5.99, 4.9
    )
    erd_cap = _add_textbox(
        s8,
        0.78,
        6.38,
        5.99,
        0.3,
        "Figure 4.2: Kimball Star Schema Relational ERD (Gold Tier)",
        font_size=10,
        bold=True,
        color=SLATE_500,
        align=PP_ALIGN.CENTER,
    )

    star_cards = [
        _add_card(
            s8,
            7.15,
            1.32,
            5.53,
            2.55,
            NAVY,
            "Verified Gold Tables & Row Counts",
            [
                (
                    "gold.dim_customer:",
                    "250,000 masked customer profiles (Cairo, Giza, Alexandria, Delta).",
                ),
                ("gold.dim_product:", "50 unified catalog products across API & scraped feeds."),
                (
                    "gold.dim_date:",
                    "1,461 calendar days (2024–2027) with YYYYMMDD surrogate keys & Egyptian "
                    "fiscal quarter mapping.",
                ),
                (
                    "gold.fact_sales:",
                    "963 verified order lines loaded idempotently from active test batch.",
                ),
            ],
            body_size=11,
        ),
        _add_card(
            s8,
            7.15,
            4.08,
            5.53,
            2.69,
            EMERALD,
            "Physical Performance & Idempotency",
            [
                (
                    "Covering Analytical Indexes:",
                    "Composite B-Tree indexes with INCLUDE (net_revenue, quantity) enable fast "
                    "Index-Only Scans.",
                ),
                (
                    "Partial Index Footprint:",
                    "idx_dim_customer_active WHERE is_active = TRUE minimizes index size.",
                ),
                (
                    "Atomic UPSERT:",
                    "ON CONFLICT (order_id, order_item_id) DO UPDATE ensures 0.00% duplicates "
                    "on re-runs.",
                ),
            ],
            body_size=11,
        ),
    ]
    apply_transition(s8, "cover_left")
    apply_animations(
        s8,
        [
            (
                "auto",
                [
                    (h8, "fade", 0, 300),
                    ([erd_frame, erd_img, erd_cap], "box_out", 150, 480),
                ],
            ),
            (
                "click",
                [
                    (star_cards[0], "fly_right", 0, 420),
                    (star_cards[1], "fly_right", 200, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s8,
        (
            "In the Gold tier, we implemented Ralph Kimball's Star Schema in PostgreSQL 16. "
            "[Click] At the center sits fact_sales joined via integer surrogate keys to 250,000 "
            "customers, 50 products, and 1,461 calendar dates."
            "Covering B-Tree indexes with INCLUDE clauses enable index-only scans, and ON "
            "CONFLICT DO UPDATE guarantees strict idempotency."
        ),
    )

    # =========================================================================
    # SLIDE 9: Apache Airflow Orchestration & Live Execution Evidence
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    h9 = _add_header(
        s9,
        "08 • Orchestration & Live Proof (dags/)",
        "Apache Airflow 2.9.2 — 7/7 Tasks Green in 2m 43s",
        9,
    )

    dag_pill_bar = _add_rect(s9, 0.65, 1.25, 12.03, 0.62, fill_color=NAVY, rounded=True)
    dag_flow_txt = _add_textbox(
        s9,
        0.85,
        1.34,
        11.63,
        0.42,
        "health_check  →  [ extract_bronze_api  ||  extract_bronze_csv  || "
        "extract_bronze_scraper ]  →  validate_quality_gate  →  transform_and_load_gold  → "
        "audit_and_log_sla",
        font_size=11.5,
        bold=True,
        color=SKY,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )

    af_left = _add_rect(
        s9, 0.65, 2.05, 5.9, 4.1, fill_color=WHITE, line_color=SLATE_200, rounded=True
    )
    af_g_img = _add_picture_fit(
        s9, os.path.join(SCREENSHOTS_DIR, "02_airflow_dag_graph_success.png"), 0.75, 2.13, 5.7, 3.65
    )
    af_g_cap = _add_textbox(
        s9,
        0.75,
        5.80,
        5.7,
        0.28,
        "Live Airflow Graph View: 7/7 Tasks Success (00:02:43)",
        font_size=10,
        bold=True,
        color=EMERALD,
        align=PP_ALIGN.CENTER,
    )

    af_right = _add_rect(
        s9, 6.78, 2.05, 5.9, 4.1, fill_color=WHITE, line_color=SLATE_200, rounded=True
    )
    af_l_img = _add_picture_fit(
        s9, os.path.join(SCREENSHOTS_DIR, "03_airflow_task_logs.png"), 6.88, 2.13, 5.7, 3.65
    )
    af_l_cap = _add_textbox(
        s9,
        6.88,
        5.80,
        5.7,
        0.28,
        "Task Logs: 97.44% Pass Rate & 6,429 Rows Quarantined",
        font_size=10,
        bold=True,
        color=BLUE,
        align=PP_ALIGN.CENTER,
    )

    af_note = _add_rect(
        s9, 0.65, 6.28, 12.03, 0.65, fill_color=EMERALD_TINT, line_color=EMERALD, rounded=True
    )
    af_note_t = _add_textbox(
        s9,
        0.85,
        6.35,
        11.63,
        0.5,
        "SLA Resilience: audit_and_log_sla uses TriggerRule.ALL_DONE to record status (SUCCESS "
        "/ WARNING / FAILED) in gold.pipeline_execution_audit even on circuit-breaker abort.",
        font_size=11.5,
        bold=True,
        color=SLATE_800,
        valign=MSO_ANCHOR.MIDDLE,
    )
    apply_transition(s9, "wipe_right")
    apply_animations(
        s9,
        [
            (
                "auto",
                [
                    (h9, "fade", 0, 300),
                    ([dag_pill_bar, dag_flow_txt], "wipe_right", 120, 480),
                    ([af_left, af_g_img, af_g_cap], "float_up", 450, 450),
                ],
            ),
            (
                "click",
                [
                    ([af_right, af_l_img, af_l_cap], "float_up", 0, 450),
                    ([af_note, af_note_t], "wipe_right", 250, 400),
                ],
            ),
        ],
    )
    _set_notes(
        s9,
        (
            "Slide 9 presents verified live execution in Apache Airflow 2.9.2. "
            "Notice the parallel ingestion branch feeding validate_quality_gate, "
            "transform_and_load_gold, and finally audit_and_log_sla."
            "All 7 tasks succeeded in 2 minutes 43 seconds. [Click] On the right are the live "
            "Quality Gate task logs showing 97.44% pass rate and 6,429 quarantined rows,"
            "and note that TriggerRule.ALL_DONE guarantees our SLA audit table always logs the "
            "outcome."
        ),
    )

    # =========================================================================
    # SLIDE 10: Docker Compose Multi-Container Infrastructure
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    h10 = _add_header(
        s10,
        "09 • DevOps & Containerization",
        "4-Container Local Infrastructure & Security Hygiene",
        10,
    )

    dep_frame = _add_rect(
        s10, 0.65, 1.32, 6.25, 5.45, fill_color=WHITE, line_color=SLATE_200, rounded=True
    )
    dep_img = _add_picture_fit(
        s10, os.path.join(DIAGRAMS_DIR, "deployment_diagram.png"), 0.78, 1.45, 5.99, 4.9
    )
    dep_cap = _add_textbox(
        s10,
        0.78,
        6.38,
        5.99,
        0.3,
        "Figure 3.3: Multi-Container Docker Compose Topology",
        font_size=10,
        bold=True,
        color=SLATE_500,
        align=PP_ALIGN.CENTER,
    )

    svc_cards = [
        _add_card(
            s10,
            7.15,
            1.32,
            5.53,
            1.25,
            BLUE,
            "postgres-warehouse (PostgreSQL 16 Alpine)",
            [
                (
                    "Port 5433 → 5432:",
                    "Auto-initializes DDLs, persistent docker_postgres_data volume, pg_isready "
                    "healthcheck.",
                )
            ],
            body_size=10.5,
        ),
        _add_card(
            s10,
            7.15,
            2.70,
            5.53,
            1.25,
            EMERALD,
            "airflow-webserver & airflow-scheduler (Airflow 2.9.2)",
            [
                (
                    "Port 8080:",
                    "Pinned requirements-airflow.txt (0 pip check issues) + stale PID cleanup "
                    "on startup.",
                )
            ],
            body_size=10.5,
        ),
        _add_card(
            s10,
            7.15,
            4.08,
            5.53,
            1.25,
            TEAL,
            "pgadmin-ui & Host Streamlit Portal",
            [
                (
                    "Ports 5050 & 8501:",
                    "Database inspection console + live interactive Streamlit BI portal.",
                )
            ],
            body_size=10.5,
        ),
        _add_card(
            s10,
            7.15,
            5.46,
            5.53,
            1.31,
            AMBER,
            "Security & Reproducibility Controls",
            [
                (
                    "Hardened Runtime:",
                    "Non-root UID 50000 inside Airflow, .env secrets excluded from Git, "
                    "single-command make up.",
                )
            ],
            body_size=10.5,
        ),
    ]
    apply_transition(s10, "push_left")
    apply_animations(
        s10,
        [
            (
                "auto",
                [
                    (h10, "fade", 0, 300),
                    ([dep_frame, dep_img, dep_cap], "box_out", 150, 480),
                ],
            ),
            (
                "click",
                [
                    (svc_cards[0], "fly_right", 0, 350),
                    (svc_cards[1], "fly_right", 140, 350),
                    (svc_cards[2], "fly_right", 280, 350),
                    (svc_cards[3], "fly_right", 420, 350),
                ],
            ),
        ],
    )
    _set_notes(
        s10,
        (
            "Reproducibility with zero paid cloud dependency is achieved via Docker Compose. "
            "[Click] PostgreSQL 16 runs on port 5433 with persistent storage; Airflow webserver "
            "and scheduler run pinned dependencies"
            "under non-root UID 50000 with automated PID cleanup; and pgAdmin plus Streamlit "
            "expose live consoles on ports 5050 and 8501."
        ),
    )

    # =========================================================================
    # SLIDE 11: Analytical SQL Views & Data Integrity Scorecard
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    h11 = _add_header(
        s11,
        "10 • Analytical Serving & SQL Integrity",
        "4 Gold Analytical Views & Zero-Defect Verification",
        11,
    )

    v_cards = [
        _add_card(
            s11,
            0.65,
            1.35,
            5.85,
            1.95,
            BLUE,
            "gold.view_daily_sales_revenue",
            [
                (
                    "Executive KPIs:",
                    "Aggregates daily GMV, Net Revenue, Total Orders, Units Sold, and Average "
                    "Order Value (AOV).",
                ),
                ("Usage:", "Powers Screen 1 trend lines and KPI cards."),
            ],
            body_size=11.5,
        ),
        _add_card(
            s11,
            6.83,
            1.35,
            5.85,
            1.95,
            TEAL,
            "gold.view_customer_cohort_retention",
            [
                (
                    "Window Functions:",
                    "Computes 30-day, 60-day, and 90-day repeat purchase retention cohorts "
                    "across acquisition months.",
                ),
                ("Usage:", "Powers Screen 3 retention & spend tiers."),
            ],
            body_size=11.5,
        ),
        _add_card(
            s11,
            0.65,
            3.55,
            5.85,
            1.95,
            EMERALD,
            "gold.view_product_category_performance",
            [
                (
                    "Margin & Share:",
                    "Ranks categories by net revenue, gross margin, ratings, and 100.00% "
                    "portfolio revenue share.",
                ),
                ("Usage:", "Powers Screen 2 category analytics."),
            ],
            body_size=11.5,
        ),
        _add_card(
            s11,
            6.83,
            3.55,
            5.85,
            1.95,
            AMBER,
            "gold.view_scraped_price_variance",
            [
                (
                    "Competitive Pricing:",
                    "Matches internal catalog against latest scraped prices (CROSS JOIN "
                    "LATERAL) into PRICE_BEAT / COMPETITIVE / MARGIN_RISK.",
                ),
                ("Usage:", "Powers Screen 2 price alert table."),
            ],
            body_size=11.5,
        ),
    ]

    int_bar = _add_rect(
        s11,
        0.65,
        5.78,
        12.03,
        1.05,
        fill_color=NAVY,
        line_color=EMERALD_BRIGHT,
        line_width_pt=1.5,
        rounded=True,
    )
    int_t = _add_textbox(
        s11,
        0.9,
        5.88,
        11.55,
        0.85,
        "Live PostgreSQL Verification Scorecard (sql/queries/01_verification_queries.sql):\n"
        "Orphan Foreign Keys: 0   •   Duplicate Orders: 0   •   Negative Net/Gross Violations: "
        "0   •   VAT Math Mismatches: 0   •   Latest Audit: #4 (SUCCESS, 97.44%)",
        font_size=12.5,
        bold=True,
        color=EMERALD_BRIGHT,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    apply_transition(s11, "split_out")
    apply_animations(
        s11,
        [
            (
                "auto",
                [
                    (h11, "fade", 0, 300),
                    (v_cards[0], "float_up", 150, 380),
                    (v_cards[1], "float_up", 300, 380),
                    (v_cards[2], "float_up", 450, 380),
                    (v_cards[3], "float_up", 600, 380),
                ],
            ),
            (
                "click",
                [
                    ([int_bar, int_t], "wipe_right", 0, 450),
                ],
            ),
        ],
    )
    _set_notes(
        s11,
        (
            "Rather than letting BI dashboards run heavy ad-hoc joins, we materialized 4 SQL "
            "analytical views in the Gold schema:"
            "daily sales revenue, window-function customer cohorts, product category share, and "
            "scraped price variance."
            "[Click] Our verification SQL suite proves zero orphan foreign keys, zero "
            "duplicates, and zero VAT calculation mismatches."
        ),
    )

    # =========================================================================
    # SLIDE 12: Live BI Dashboard Showcase — Part 1 (Dark Theme)
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    h12 = _add_header(
        s12,
        "11 • Interactive BI Portal (Screens 1 & 2)",
        "Executive Revenue Overview & Product Margin Analytics",
        12,
        dark=True,
    )

    sc1_box = _add_rect(
        s12,
        0.55,
        1.32,
        6.0,
        4.75,
        fill_color=SLATE_800,
        line_color=SKY,
        line_width_pt=1.0,
        rounded=True,
    )
    sc1_img = _add_picture_fit(
        s12,
        os.path.join(SCREENSHOTS_DIR, "04_dashboard_screen1_executive.png"),
        0.65,
        1.42,
        5.8,
        4.15,
    )
    sc1_cap = _add_textbox(
        s12,
        0.65,
        5.65,
        5.8,
        0.35,
        "Screen 1: Live GMV, Net Revenue, AOV, Payment Mix & Territory Breakdown",
        font_size=10.5,
        bold=True,
        color=SKY,
        align=PP_ALIGN.CENTER,
    )

    sc2_box = _add_rect(
        s12,
        6.78,
        1.32,
        6.0,
        4.75,
        fill_color=SLATE_800,
        line_color=EMERALD_BRIGHT,
        line_width_pt=1.0,
        rounded=True,
    )
    sc2_img = _add_picture_fit(
        s12,
        os.path.join(SCREENSHOTS_DIR, "05_dashboard_screen2_products.png"),
        6.88,
        1.42,
        5.8,
        4.15,
    )
    sc2_cap = _add_textbox(
        s12,
        6.88,
        5.65,
        5.8,
        0.35,
        "Screen 2: Product Category Revenue Share & Competitor Price Variance",
        font_size=10.5,
        bold=True,
        color=EMERALD_BRIGHT,
        align=PP_ALIGN.CENTER,
    )

    sync_bar = _add_rect(
        s12, 0.55, 6.24, 12.23, 0.68, fill_color=NAVY, line_color=EMERALD_BRIGHT, rounded=True
    )
    sync_txt = _add_textbox(
        s12,
        0.75,
        6.32,
        11.83,
        0.52,
        "Real-Time Warehouse Sync Verified: Live PostgreSQL insert/delete test "
        "(ORD-LIVE-VERIFY) reflected immediately on Refresh Live Metrics without caching lag.",
        font_size=12,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    apply_transition(s12, "fade")
    apply_animations(
        s12,
        [
            (
                "auto",
                [
                    (h12, "fade", 0, 300),
                    ([sc1_box, sc1_img, sc1_cap], "float_up", 180, 450),
                ],
            ),
            (
                "click",
                [
                    ([sc2_box, sc2_img, sc2_cap], "float_up", 0, 450),
                    ([sync_bar, sync_txt], "wipe_right", 220, 400),
                ],
            ),
        ],
    )
    _set_notes(
        s12,
        (
            "Here are live screenshots from our Streamlit & Plotly BI portal running on "
            "localhost:8501."
            "Screen 1 tracks daily revenue trends, order volume, payment shares, and city "
            "breakdowns."
            "[Click] Screen 2 tracks category performance and competitor scraped price variance "
            "alerts."
            "We also verified live synchronization by inserting and deleting a test order "
            "directly in PostgreSQL and confirming instant KPI updates."
        ),
    )

    # =========================================================================
    # SLIDE 13: Live BI Dashboard Showcase — Part 2 (Dark Theme)
    # =========================================================================
    s13 = prs.slides.add_slide(blank_layout)
    h13 = _add_header(
        s13,
        "12 • Interactive BI Portal (Screens 3 & 4)",
        "Customer Cohorts & Pipeline Quality / DLQ Observability",
        13,
        dark=True,
    )

    sc3_box = _add_rect(
        s13,
        0.55,
        1.32,
        6.0,
        4.75,
        fill_color=SLATE_800,
        line_color=AMBER_BRIGHT,
        line_width_pt=1.0,
        rounded=True,
    )
    sc3_img = _add_picture_fit(
        s13,
        os.path.join(SCREENSHOTS_DIR, "06_dashboard_screen3_cohorts.png"),
        0.65,
        1.42,
        5.8,
        4.15,
    )
    sc3_cap = _add_textbox(
        s13,
        0.65,
        5.65,
        5.8,
        0.35,
        "Screen 3: 30 / 60 / 90-Day Retention Cohorts & Masked Customer Insights",
        font_size=10.5,
        bold=True,
        color=AMBER_BRIGHT,
        align=PP_ALIGN.CENTER,
    )

    sc4_box = _add_rect(
        s13,
        6.78,
        1.32,
        6.0,
        4.75,
        fill_color=SLATE_800,
        line_color=SKY,
        line_width_pt=1.0,
        rounded=True,
    )
    sc4_img = _add_picture_fit(
        s13,
        os.path.join(SCREENSHOTS_DIR, "07_dashboard_screen4_quality_dlq.png"),
        6.88,
        1.42,
        5.8,
        4.15,
    )
    sc4_cap = _add_textbox(
        s13,
        6.88,
        5.65,
        5.8,
        0.35,
        "Screen 4: Audit #4 (97.44% Pass, SUCCESS) & Silver DLQ Breakdown",
        font_size=10.5,
        bold=True,
        color=SKY,
        align=PP_ALIGN.CENTER,
    )

    dlq_bar = _add_rect(
        s13, 0.55, 6.24, 12.23, 0.68, fill_color=NAVY, line_color=AMBER_BRIGHT, rounded=True
    )
    dlq_txt = _add_textbox(
        s13,
        0.75,
        6.32,
        11.83,
        0.52,
        "Complete Lineage Visibility: Every quarantined row in Silver DLQ is categorized by "
        "error code and audited alongside SLA duration.",
        font_size=12,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        valign=MSO_ANCHOR.MIDDLE,
    )
    apply_transition(s13, "push_left")
    apply_animations(
        s13,
        [
            (
                "auto",
                [
                    (h13, "fade", 0, 300),
                    ([sc3_box, sc3_img, sc3_cap], "float_up", 180, 450),
                ],
            ),
            (
                "click",
                [
                    ([sc4_box, sc4_img, sc4_cap], "float_up", 0, 450),
                    ([dlq_bar, dlq_txt], "wipe_right", 220, 400),
                ],
            ),
        ],
    )
    _set_notes(
        s13,
        (
            "Screens 3 and 4 complete the analytical serving layer. Screen 3 monitors customer "
            "cohort retention across 30, 60, and 90 days."
            "[Click] Screen 4 gives Data Engineers real-time observability over the latest "
            "Airflow audit run (#4, 97.44%, SUCCESS)"
            "and visualizes every quarantined error classification in the Silver DLQ."
        ),
    )

    # =========================================================================
    # SLIDE 14: Software Engineering QA, Hardening & CI/CD
    # =========================================================================
    s14 = prs.slides.add_slide(blank_layout)
    h14 = _add_header(
        s14,
        "13 • Quality Assurance & CI/CD",
        "62/62 CI Tests Passing, 94% ETL Coverage & Zero Lint Errors",
        14,
    )

    # Left: Coverage Bars Visual Card
    cov_panel = _add_rect(
        s14, 0.65, 1.32, 6.1, 5.45, fill_color=WHITE, line_color=SLATE_200, rounded=True
    )
    cov_title = _add_textbox(
        s14,
        0.9,
        1.48,
        5.6,
        0.38,
        "Pytest Statement Coverage by Module",
        font_size=15,
        bold=True,
        color=NAVY,
    )
    cov_rows = [
        ("src/transformation/star_transformer.py", 0.99, EMERALD),
        ("src/extraction/csv_extractor.py", 0.97, BLUE),
        ("src/transformation/cleaner.py", 0.96, EMERALD),
        ("src/quality/quality_gate.py", 0.96, TEAL),
        ("src/loading/postgres_loader.py", 0.95, BLUE),
        ("src/extraction/api & scraper", 0.94, TEAL),
        ("src/quality/contracts.py", 0.92, AMBER),
    ]
    bar_anim_targets = []
    for idx, (mod_name, pct, clr) in enumerate(cov_rows):
        y = 2.02 + idx * 0.64
        lbl = _add_textbox(
            s14, 0.9, y, 4.4, 0.25, mod_name, font_size=10.5, bold=True, color=SLATE_700
        )
        pct_lbl = _add_textbox(
            s14,
            5.35,
            y,
            1.1,
            0.25,
            f"{int(pct * 100)}%",
            font_size=10.5,
            bold=True,
            color=clr,
            align=PP_ALIGN.RIGHT,
        )
        track = _add_rect(s14, 0.9, y + 0.28, 5.55, 0.18, fill_color=SLATE_100, rounded=False)
        fill_bar = _add_rect(s14, 0.9, y + 0.28, 5.55 * pct, 0.18, fill_color=clr, rounded=False)
        bar_anim_targets.append((lbl, pct_lbl, track, fill_bar))

    # Right: CI/CD & Hardening Fixes
    ci_card = _add_card(
        s14,
        7.0,
        1.32,
        5.68,
        2.45,
        BLUE,
        "GitHub Actions CI/CD Pipeline (.github/workflows/ci-cd.yml)",
        [
            (
                "Automated Checks on Every Push:",
                "Flake8 (0 errors) → bytecode compileall → live PostgreSQL 16 service schema "
                "init → pytest --cov.",
            ),
            (
                "Verified CI Outcome:",
                "62 passed, 0 failed, 0 skipped (90% coverage across full src/).",
            ),
            (
                "Local Verification:",
                "61 passed, 1 skipped (Airflow DagBag verified inside scheduler container).",
            ),
        ],
        body_size=11,
    )
    fix_card = _add_card(
        s14,
        7.0,
        3.98,
        5.68,
        2.79,
        EMERALD,
        "Key Production Hardening Improvements Completed",
        [
            (
                "Multi-Chunk Batch Fix:",
                "Added replace_batch=False in PostgresDataLoader so chunk loops preserve all "
                "6,429 DLQ rows.",
            ),
            (
                "Airflow Observability:",
                "Added _DynamicStdoutHandler & re-raising in log_audit_run; resolved webserver "
                "PID lock.",
            ),
            (
                "Optional Schema & Series Guards:",
                "Hardened cleaner/transformer missing columns and Dashboard Screen 4 audit "
                "Series check.",
            ),
        ],
        body_size=11,
    )

    bar_items_flat = []
    for idx, (lbl, pct_lbl, track, fill_bar) in enumerate(bar_anim_targets):
        bar_items_flat.append(([lbl, pct_lbl, track], "fade", idx * 70, 250))
        bar_items_flat.append((fill_bar, "wipe_right", 80 + idx * 90, 420))

    apply_transition(s14, "wipe_right")
    apply_animations(
        s14,
        [
            (
                "auto",
                [
                    (h14, "fade", 0, 300),
                    ([cov_panel, cov_title], "fade", 120, 320),
                    *bar_items_flat,
                ],
            ),
            (
                "click",
                [
                    (ci_card, "fly_right", 0, 420),
                    (fix_card, "fly_right", 200, 420),
                ],
            ),
        ],
    )
    _set_notes(
        s14,
        (
            "Engineering quality is verified continuously rather than manually. On the left is "
            "statement coverage across core ETL modules ranging from 92% to 99%."
            "[Click] Every push triggers GitHub Actions CI with a live PostgreSQL 16 service "
            "container, passing 62 out of 62 tests cleanly."
            "We also hardened multi-chunk batch writes, Airflow task logging, PID startup "
            "cleanup, and dashboard edge cases."
        ),
    )

    # =========================================================================
    # SLIDE 15: Conclusion, Live Demo Readiness & Q&A
    # =========================================================================
    s15 = prs.slides.add_slide(blank_layout)
    _set_bg(s15, NAVY_DARK)
    logo_banner_15 = _add_rect(s15, 0, 0, 13.333, 1.15, fill_color=WHITE)
    accent_15 = _add_rect(s15, 0, 1.15, 13.333, 0.06, fill_color=EMERALD_BRIGHT)
    l15_1 = _add_picture_fit(s15, depi_logo, 0.65, 0.1, 1.5, 0.95)
    l15_2 = _add_picture_fit(s15, eyouth_logo, 5.65, 0.22, 2.0, 0.7)
    l15_3 = _add_picture_fit(s15, mcit_logo, 10.65, 0.14, 2.0, 0.85)

    end_title = _add_textbox(
        s15,
        0.85,
        1.55,
        11.6,
        0.7,
        "Thank You — Ready for Live Demo & Oral Defense Q&A",
        font_size=32,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
    )
    end_sub = _add_textbox(
        s15,
        1.2,
        2.25,
        10.9,
        0.45,
        (
            "E-Commerce Data Integration & Analytics Pipeline  •  "
            "Bola Gehad Sarofim & Mohammed Ali Abubaker  •  DEPI 2026"
        ),
        font_size=14,
        bold=False,
        color=SKY,
        align=PP_ALIGN.CENTER,
    )

    ach_box = _add_rect(s15, 0.85, 2.95, 5.7, 3.6, fill_color=NAVY, line_color=BLUE, rounded=True)
    ach_hdr = _add_textbox(
        s15,
        1.1,
        3.12,
        5.2,
        0.35,
        "DELIVERED CAPSTONE OUTCOMES",
        font_size=13,
        bold=True,
        color=EMERALD_BRIGHT,
    )
    ach_list = _add_bullets(
        s15,
        1.1,
        3.58,
        5.2,
        2.8,
        [
            ("Medallion DW:", "Bronze → Silver DLQ → Gold Star Schema in PostgreSQL 16."),
            ("Orchestration:", "Airflow 2.9.2 DAG verified 7/7 success in 00:02:43."),
            ("Data Quality:", "97.44% pass rate, 6,429 quarantined rows, 0 math defects."),
            ("Verification:", "62/62 CI tests passing & live 4-screen BI portal."),
        ],
        font_size=12,
        title_color=SKY,
        body_color=SLATE_200,
        space_after=10,
    )

    demo_box = _add_rect(
        s15, 6.78, 2.95, 5.7, 3.6, fill_color=NAVY, line_color=EMERALD_BRIGHT, rounded=True
    )
    demo_hdr = _add_textbox(
        s15,
        7.03,
        3.12,
        5.2,
        0.35,
        "LIVE VERIFICATION ENDPOINTS",
        font_size=13,
        bold=True,
        color=AMBER_BRIGHT,
    )
    demo_list = _add_bullets(
        s15,
        7.03,
        3.58,
        5.2,
        2.8,
        [
            ("Airflow Web UI:", "http://localhost:8080 (DAG Graph, Task Logs)"),
            ("Streamlit BI Portal:", "http://localhost:8501 (4 Live Analytics Screens)"),
            ("pgAdmin Console:", "http://localhost:5050 (localhost:5433 ecommerce_dw)"),
            ("GitHub & CI:", "github.com/BolaGehad/Depi-Graduation-Project"),
        ],
        font_size=12,
        title_color=EMERALD_BRIGHT,
        body_color=WHITE,
        space_after=10,
    )
    apply_transition(s15, "fade")
    apply_animations(
        s15,
        [
            (
                "auto",
                [
                    ([logo_banner_15, accent_15, l15_1, l15_2, l15_3], "wipe_down", 50, 400),
                    (end_title, "float_up", 250, 480),
                    (end_sub, "fade", 480, 400),
                    ([ach_box, ach_hdr, ach_list], "fly_left", 680, 450),
                    ([demo_box, demo_hdr, demo_list], "fly_right", 850, 450),
                ],
            ),
        ],
    )
    _set_notes(
        s15,
        (
            "Thank you very much for your attention. All four Docker containers and our live "
            "Streamlit BI portal are running locally"
            "and ready for live demonstration alongside our GitHub Actions CI suite. We welcome "
            "your questions."
        ),
    )

    os.makedirs(os.path.dirname(OUTPUT_PPTX), exist_ok=True)
    prs.save(OUTPUT_PPTX)
    print(f"[SUCCESS] Generated animated presentation: {OUTPUT_PPTX} ({len(prs.slides)} slides)")
    return OUTPUT_PPTX


if __name__ == "__main__":
    build_presentation()
