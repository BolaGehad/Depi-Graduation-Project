"""
scripts/build_r4_infographic.py
-----------------------------
Generates the official DEPI Round 4 Project Infographic strictly matching
DEPI_R4_Project_Infographic_Simple_Guide_with Examples.pdf:
  - Single 16:9 Landscape slide (2560 x 1440 px)
  - Official DEPI branding in top-left (~8% slide height)
  - Deep Blue / Purple / Cyan / Orange / Green palette on clean light background
  - Keyword-driven Left-to-Right roadmap (< 30s scannability, zero paragraphs)
  - Strictly grounded project metrics, architecture, timeline, deliverables, and QR link
Outputs:
  - docs/04_final_reports/DEPI_R4_Project_Infographic_2560x1440.png
  - docs/04_final_reports/DEPI_R4_Project_Infographic.pptx (1-slide PowerPoint/Google Slides)
  - docs/04_final_reports/DEPI_R4_Project_Infographic.pdf (1-page 16:9 PDF)
"""

import base64
import os
import subprocess

from PIL import Image
from pptx import Presentation
from pptx.util import Inches

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
LOGOS_DIR = os.path.join(DOCS_DIR, "assets", "logos")
OUT_DIR = os.path.join(DOCS_DIR, "04_final_reports")

OUT_PNG = os.path.join(OUT_DIR, "DEPI_R4_Project_Infographic_2560x1440.png")
OUT_PPTX = os.path.join(OUT_DIR, "DEPI_R4_Project_Infographic.pptx")
OUT_PDF = os.path.join(OUT_DIR, "DEPI_R4_Project_Infographic.pdf")

GITHUB_URL = "https://github.com/BolaGehad/Depi-Graduation-Project"


def _to_data_uri(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower().lstrip(".")
    mime = "image/svg+xml" if ext == "svg" else f"image/{ext}"
    with open(file_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _build_qr_svg(url: str, tmp_svg: str) -> str:
    subprocess.run(
        ["qrencode", "-t", "SVG", "-m", "1", "-o", tmp_svg, url],
        check=True,
    )
    return _to_data_uri(tmp_svg)


def _svg_icon(name: str, color: str = "#FFFFFF", size: int = 24) -> str:
    paths = {
        "layers": (
            '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
            '<polyline points="2 17 12 22 22 17"/>'
            '<polyline points="2 12 12 17 22 12"/>'
        ),
        "alert": (
            '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 '
            '3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/>'
            '<line x1="12" y1="17" x2="12.01" y2="17"/>'
        ),
        "users": (
            '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
            '<circle cx="9" cy="7" r="4"/>'
            '<path d="M23 21v-2a4 4 0 0 0-3-3.87"/>'
            '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
        ),
        "workflow": (
            '<rect x="3" y="3" width="6" height="6" rx="1"/>'
            '<rect x="15" y="3" width="6" height="6" rx="1"/>'
            '<rect x="9" y="15" width="6" height="6" rx="1"/>'
            '<path d="M6 9v3a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V9"/>'
            '<line x1="12" y1="14" x2="12" y2="15"/>'
        ),
        "cpu": (
            '<rect x="4" y="4" width="16" height="16" rx="2"/>'
            '<rect x="9" y="9" width="6" height="6"/>'
            '<line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/>'
            '<line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/>'
            '<line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/>'
            '<line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/>'
        ),
        "gauge": (
            '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>'
        ),
        "shield": (
            '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>'
            '<polyline points="9 12 11 14 15 10"/>'
        ),
        "check_circle": (
            '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>'
            '<polyline points="22 4 12 14.01 9 11.01"/>'
        ),
        "database": (
            '<ellipse cx="12" cy="5" rx="9" ry="3"/>'
            '<path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>'
            '<path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>'
        ),
        "clock": (
            '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>'
        ),
        "chart": (
            '<line x1="18" y1="20" x2="18" y2="10"/>'
            '<line x1="12" y1="20" x2="12" y2="4"/>'
            '<line x1="6" y1="20" x2="6" y2="14"/>'
        ),
        "globe": (
            '<circle cx="12" cy="12" r="10"/>'
            '<line x1="2" y1="12" x2="22" y2="12"/>'
            '<path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 '
            '15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>'
        ),
    }
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        f'{paths[name]}</svg>'
    )


def build_infographic() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    depi_uri = _to_data_uri(os.path.join(LOGOS_DIR, "depi_logo.png"))
    eyouth_uri = _to_data_uri(os.path.join(LOGOS_DIR, "eyouth_logo.svg"))
    mcit_uri = _to_data_uri(os.path.join(LOGOS_DIR, "mcit_logo.png"))
    qr_uri = _build_qr_svg(GITHUB_URL, "/tmp/depi_r4_qr.svg")

    stack_items = [
        ("Python 3.11 / 3.12", "#1D4ED8"),
        ("Apache Airflow 2.9", "#0891B2"),
        ("PostgreSQL 16", "#0F2942"),
        ("Pandas", "#6D28D9"),
        ("Pydantic v2", "#D97706"),
        ("Docker Compose", "#0284C7"),
        ("Streamlit & Plotly", "#E11D48"),
        ("BeautifulSoup4", "#059669"),
        ("Requests", "#0369A1"),
        ("SQLAlchemy & psycopg2", "#334155"),
        ("pgAdmin 4", "#1E40AF"),
        ("Pytest (94% Cov)", "#0F766E"),
        ("Flake8 + GitHub CI", "#4F46E5"),
    ]
    badges_html = "".join(
        f'<span class="tech-badge" style="border-color:{clr}33; background:{clr}0D; color:{clr};">'
        f'<span class="dot" style="background:{clr};"></span>{name}</span>'
        for name, clr in stack_items
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 2560px;
    height: 1440px;
    overflow: hidden;
    font-family: 'Segoe UI', Roboto, Arial, sans-serif;
    background: linear-gradient(145deg, #F1F5F9 0%, #FFFFFF 48%, #EEF2FF 100%);
    color: #0F172A;
    display: flex;
    flex-direction: column;
    padding: 28px 40px 24px 40px;
    gap: 20px;
  }}

  /* TOP BRANDING & HEADER (~8.5% height = ~122px) */
  .top-header {{
    height: 122px;
    background: #FFFFFF;
    border: 2px solid #CBD5E1;
    border-top: 8px solid #0F2942;
    border-radius: 20px;
    padding: 14px 28px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    box-shadow: 0 10px 28px rgba(15, 41, 66, 0.08);
  }}
  .brand-left {{
    display: flex;
    align-items: center;
    gap: 18px;
    min-width: 470px;
  }}
  .brand-left img.depi {{ height: 86px; width: auto; }}
  .brand-text .depi-main {{
    font-size: 20px; font-weight: 800; color: #0F2942; letter-spacing: 0.4px;
  }}
  .brand-text .depi-sub {{
    font-size: 16px; font-weight: 600; color: #475569; margin-top: 2px;
  }}
  .track-pill {{
    display: inline-block;
    margin-top: 5px;
    background: linear-gradient(90deg, #1D4ED8, #0891B2);
    color: #FFFFFF;
    font-size: 15px;
    font-weight: 800;
    padding: 4px 14px;
    border-radius: 99px;
  }}
  .title-center {{
    text-align: center;
    flex: 1;
    padding: 0 24px;
  }}
  .title-center h1 {{
    font-size: 40px;
    font-weight: 900;
    color: #0F2942;
    letter-spacing: -0.5px;
    line-height: 1.1;
  }}
  .title-center .one-liner {{
    font-size: 19px;
    font-weight: 600;
    color: #334155;
    margin-top: 6px;
  }}
  .title-center .one-liner strong {{ color: #1D4ED8; }}
  .brand-right {{
    display: flex;
    align-items: center;
    gap: 20px;
    min-width: 420px;
    justify-content: flex-end;
  }}
  .brand-right img.eyouth {{ height: 34px; }}
  .brand-right img.mcit {{ height: 76px; }}

  /* MAIN 3-COLUMN ROADMAP GRID */
  .main-grid {{
    flex: 1;
    display: grid;
    grid-template-columns: 640px 1fr 640px;
    gap: 24px;
    align-items: stretch;
  }}
  .col {{
    display: flex;
    flex-direction: column;
    gap: 18px;
  }}

  /* GLASS / ELEVATED CARDS */
  .card {{
    background: rgba(255, 255, 255, 0.94);
    border: 2px solid #CBD5E1;
    border-radius: 20px;
    padding: 18px 22px;
    box-shadow: 0 10px 26px rgba(15, 23, 42, 0.06);
    display: flex;
    flex-direction: column;
  }}
  .card-hdr {{
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 12px;
  }}
  .num-badge {{
    width: 42px; height: 42px;
    border-radius: 12px;
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 900;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}
  .icon-pill {{
    width: 42px; height: 42px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }}
  .card-title {{
    font-size: 22px;
    font-weight: 800;
    color: #0F2942;
    letter-spacing: 0.2px;
    text-transform: uppercase;
  }}
  .card-sub {{
    font-size: 14.5px;
    font-weight: 600;
    color: #64748B;
  }}

  ul.kw-list {{
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  ul.kw-list li {{
    display: flex;
    align-items: flex-start;
    gap: 10px;
    font-size: 18px;
    line-height: 1.32;
    color: #1E293B;
    font-weight: 500;
  }}
  .bullet-dot {{
    width: 10px; height: 10px;
    border-radius: 50%;
    margin-top: 7px;
    flex-shrink: 0;
  }}

  /* STAKEHOLDER MINI CHIPS */
  .user-chips {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-top: 6px;
  }}
  .u-chip {{
    background: #ECFEFF;
    border: 1.5px solid #67E8F9;
    border-radius: 14px;
    padding: 16px 10px;
    text-align: center;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
  }}
  .stakeholder-foot {{
    margin-top: auto;
    background: #F0F9FF;
    border: 1.5px solid #BAE6FD;
    border-radius: 14px;
    padding: 14px 16px;
    font-size: 16.5px;
    font-weight: 700;
    color: #0F2942;
    line-height: 1.38;
  }}
  .u-chip .utitle {{ font-size: 16.5px; font-weight: 800; color: #0E7490; margin-top: 4px; }}
  .u-chip .udesc {{ font-size: 14px; font-weight: 600; color: #334155; margin-top: 2px; }}

  /* CENTER HERO: ARCHITECTURE & STACK */
  .arch-card {{
    flex: 1.55;
    border-color: #93C5FD;
    background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
  }}
  .arch-flow {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 14px;
    margin-top: 4px;
  }}
  .tier-row {{
    display: flex;
    align-items: stretch;
    gap: 12px;
  }}
  .stage-box {{
    flex: 1;
    border-radius: 16px;
    padding: 14px 16px;
    border: 2px solid #CBD5E1;
    background: #FFFFFF;
    display: flex;
    flex-direction: column;
    justify-content: center;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
  }}
  .stage-hdr {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 19px;
    font-weight: 800;
    margin-bottom: 6px;
  }}
  .stage-kw {{
    font-size: 16.5px;
    font-weight: 600;
    color: #334155;
    line-height: 1.35;
  }}
  .flow-arrow-h {{
    display: flex;
    align-items: center;
    font-size: 32px;
    font-weight: 900;
    color: #1D4ED8;
  }}
  .flow-arrow-v {{
    text-align: center;
    font-size: 26px;
    font-weight: 900;
    color: #0891B2;
    line-height: 0.9;
  }}

  /* GOLD STAR SCHEMA STRIP INSIDE ARCH */
  .star-strip {{
    background: linear-gradient(135deg, #0B192C, #0F2942);
    color: #FFFFFF;
    border-radius: 16px;
    padding: 14px 18px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    border: 2px solid #10B981;
  }}
  .star-left {{ font-size: 18px; font-weight: 800; color: #34D399; }}
  .star-pills {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
  }}
  .s-pill {{
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-radius: 10px;
    padding: 7px 10px;
    font-size: 15.5px;
    font-weight: 700;
    color: #FFFFFF;
    text-align: center;
  }}
  .s-pill span {{ color: #38BDF8; font-weight: 800; }}

  /* TECH STACK BADGES CARD */
  .stack-card {{
    flex: 0 0 auto;
    border-color: #C4B5FD;
  }}
  .badges-wrap {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px 9px;
    margin-top: 2px;
  }}
  .tech-badge {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 7px 13px;
    border-radius: 99px;
    border: 2px solid;
    font-size: 15.5px;
    font-weight: 800;
  }}
  .tech-badge .dot {{ width: 9px; height: 9px; border-radius: 50%; }}

  /* DEVELOPMENT TIMELINE STRIP */
  .timeline-card {{
    padding: 14px 22px;
    border-color: #BAE6FD;
  }}
  .tl-steps {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 4px;
  }}
  .tl-node {{
    flex: 1;
    background: #F8FAFC;
    border: 1.5px solid #CBD5E1;
    border-top: 4px solid #1D4ED8;
    border-radius: 12px;
    padding: 8px 10px;
    text-align: center;
  }}
  .tl-node .m {{ font-size: 14.5px; font-weight: 900; color: #1D4ED8; }}
  .tl-node .t {{ font-size: 15.5px; font-weight: 700; color: #0F172A; margin-top: 2px; }}
  .tl-arr {{ font-size: 22px; font-weight: 900; color: #64748B; }}

  /* RIGHT COLUMN: KPI GRID & OUTCOMES */
  .kpi-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }}
  .kpi-box {{
    border-radius: 16px;
    padding: 12px 14px;
    border: 2px solid;
    text-align: center;
  }}
  .kpi-val {{ font-size: 33px; font-weight: 900; line-height: 1.05; }}
  .kpi-lbl {{ font-size: 16px; font-weight: 800; color: #0F172A; margin-top: 4px; }}
  .kpi-sub {{ font-size: 13.5px; font-weight: 600; color: #475569; margin-top: 2px; }}

  .outcomes-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-top: 4px;
  }}
  .out-pill {{
    display: flex;
    align-items: center;
    gap: 10px;
    background: #ECFDF5;
    border: 1.5px solid #6EE7B7;
    border-radius: 12px;
    padding: 12px 14px;
    font-size: 17.5px;
    font-weight: 800;
    color: #065F46;
  }}
  .chk {{
    width: 24px; height: 24px;
    border-radius: 50%;
    background: #059669;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 15px;
    flex-shrink: 0;
  }}
  .future-strip {{
    margin-top: auto;
    background: #FFFBEB;
    border: 1.5px solid #FCD34D;
    border-radius: 12px;
    padding: 11px 14px;
    font-size: 16px;
    font-weight: 700;
    color: #92400E;
  }}

  /* FOOTER STRIP */
  .footer-bar {{
    height: 82px;
    background: linear-gradient(90deg, #0B192C 0%, #0F2942 65%, #1D4ED8 100%);
    border-radius: 18px;
    padding: 10px 26px;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }}
  .ftr-team {{ font-size: 18px; font-weight: 700; }}
  .ftr-team span.lbl {{ color: #38BDF8; font-weight: 800; margin-right: 6px; }}
  .ftr-team span.sup {{ color: #34D399; font-weight: 800; margin-left: 18px; }}
  .ftr-right {{
    display: flex;
    align-items: center;
    gap: 18px;
  }}
  .repo-txt {{ text-align: right; }}
  .repo-txt .rlbl {{ font-size: 14px; font-weight: 700; color: #38BDF8; }}
  .repo-txt .rurl {{ font-size: 17.5px; font-weight: 800; color: #FFFFFF; }}
  .qr-frame {{
    background: #FFFFFF;
    padding: 4px;
    border-radius: 10px;
    height: 64px;
    width: 64px;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .qr-frame img {{ width: 56px; height: 56px; display: block; }}
</style>
</head>
<body>

  <!-- TOP BRANDING HEADER (~8.5% height) -->
  <header class="top-header">
    <div class="brand-left">
      <img class="depi" src="{depi_uri}" alt="DEPI Logo">
      <div class="brand-text">
        <div class="depi-main">DEPI • Digital Egypt Pioneers Initiative</div>
        <div class="depi-sub">Graduation Project Showcase • Round 4</div>
        <span class="track-pill">Track: Data Engineering</span>
      </div>
    </div>
    <div class="title-center">
      <h1>E-Commerce Data Integration &amp; Analytics Pipeline</h1>
      <div class="one-liner">
        End-to-end <strong>Medallion Data Platform</strong> converting fragmented feeds
        into trusted <strong>Kimball BI</strong> in &lt; 3 min
      </div>
    </div>
    <div class="brand-right">
      <img class="eyouth" src="{eyouth_uri}" alt="EYouth">
      <img class="mcit" src="{mcit_uri}" alt="MCIT">
    </div>
  </header>

  <!-- 3-COLUMN HORIZONTAL ROADMAP -->
  <main class="main-grid">

    <!-- LEFT COLUMN: 01 OVERVIEW -> 02 PROBLEM -> 03 TARGET USERS -->
    <section class="col">
      <div class="card" style="border-left: 8px solid #1D4ED8;">
        <div class="card-hdr">
          <div class="num-badge" style="background:#1D4ED8;">01</div>
          <div>
            <div class="card-title">Project Overview</div>
            <div class="card-sub">Automated Batch Integration Engine</div>
          </div>
          <div class="icon-pill" style="background:#EFF6FF; margin-left:auto;">
            {_svg_icon("layers", "#1D4ED8", 24)}
          </div>
        </div>
        <ul class="kw-list">
          <li>
            <span class="bullet-dot" style="background:#1D4ED8;"></span>
            <span><strong>Sources:</strong> REST API, Web Scraper &amp; CSV chunks</span>
          </li>
          <li>
            <span class="bullet-dot" style="background:#1D4ED8;"></span>
            <span><strong>Pipeline:</strong> Extract → Validate → Transform → Star Schema</span>
          </li>
          <li>
            <span class="bullet-dot" style="background:#1D4ED8;"></span>
            <span><strong>Scale:</strong> 250K customers • Up to 5M orders locally</span>
          </li>
        </ul>
      </div>

      <div class="card" style="border-left: 8px solid #D97706;">
        <div class="card-hdr">
          <div class="num-badge" style="background:#D97706;">02</div>
          <div>
            <div class="card-title">Business Problem</div>
            <div class="card-sub">Why Legacy Analytics Failed</div>
          </div>
          <div class="icon-pill" style="background:#FFFBEB; margin-left:auto;">
            {_svg_icon("alert", "#D97706", 24)}
          </div>
        </div>
        <ul class="kw-list">
          <li>
            <span class="bullet-dot" style="background:#D97706;"></span>
            <span><strong>Unlinked Silos:</strong> Isolated catalog, price &amp; order feeds</span>
          </li>
          <li>
            <span class="bullet-dot" style="background:#D97706;"></span>
            <span><strong>Corrupt Data (2%–5%):</strong> Negative prices,
              bad dates &amp; dupes</span>
          </li>
          <li>
            <span class="bullet-dot" style="background:#D97706;"></span>
            <span><strong>72+ Hr Latency:</strong> Delayed KPIs &amp; exposed raw PII</span>
          </li>
        </ul>
      </div>

      <div class="card" style="border-left: 8px solid #0891B2; flex: 1;">
        <div class="card-hdr">
          <div class="num-badge" style="background:#0891B2;">03</div>
          <div>
            <div class="card-title">Target Stakeholders</div>
            <div class="card-sub">Who Relies on This Platform</div>
          </div>
          <div class="icon-pill" style="background:#ECFEFF; margin-left:auto;">
            {_svg_icon("users", "#0891B2", 24)}
          </div>
        </div>
        <div class="user-chips">
          <div class="u-chip">
            {_svg_icon("chart", "#0891B2", 26)}
            <div class="utitle">Executives</div>
            <div class="udesc">Daily GMV &amp; AOV</div>
          </div>
          <div class="u-chip">
            {_svg_icon("globe", "#0891B2", 26)}
            <div class="utitle">Category Leads</div>
            <div class="udesc">Competitor Pricing</div>
          </div>
          <div class="u-chip">
            {_svg_icon("shield", "#0891B2", 26)}
            <div class="utitle">Data Engineers</div>
            <div class="udesc">DLQ &amp; SLA Logs</div>
          </div>
        </div>
        <div class="stakeholder-foot">
          <strong>Live Serving Impact:</strong> $1.39M Net Revenue • $5,658.91 AOV •
          245 Verified Orders across Bilingual Markets
        </div>
      </div>
    </section>

    <!-- CENTER COLUMN: 04 SYSTEM ARCHITECTURE FLOW -> 05 TECH STACK -> 06 TIMELINE -->
    <section class="col">
      <div class="card arch-card" style="border-top: 8px solid #1D4ED8;">
        <div class="card-hdr" style="margin-bottom: 10px;">
          <div class="num-badge" style="background:#0F2942;">04</div>
          <div>
            <div class="card-title">System Architecture • Medallion Flow</div>
            <div class="card-sub">Orchestrated by Apache Airflow 2.9.2 inside Docker Compose</div>
          </div>
          <div class="icon-pill" style="background:#EFF6FF; margin-left:auto;">
            {_svg_icon("workflow", "#1D4ED8", 24)}
          </div>
        </div>

        <div class="arch-flow">
          <div class="tier-row">
            <div class="stage-box" style="border-color:#93C5FD; background:#EFF6FF;">
              <div class="stage-hdr" style="color:#1D4ED8;">
                {_svg_icon("globe", "#1D4ED8", 22)} Multi-Source Ingestion
              </div>
              <div class="stage-kw">REST API (Backoff) • Web Scraper (BS4) • CSV (10K Chunks)</div>
            </div>
            <div class="flow-arrow-h">→</div>
            <div class="stage-box" style="border-color:#FCD34D; background:#FFFBEB;">
              <div class="stage-hdr" style="color:#B45309;">
                {_svg_icon("database", "#B45309", 22)} Bronze Tier (Raw)
              </div>
              <div class="stage-kw">
                Immutable JSONB Landing • Batch Stamps (<code>_batch_id</code>)
              </div>
            </div>
          </div>

          <div class="flow-arrow-v">↓</div>

          <div class="tier-row">
            <div class="stage-box" style="border-color:#C4B5FD; background:#F5F3FF;">
              <div class="stage-hdr" style="color:#6D28D9;">
                {_svg_icon("shield", "#6D28D9", 22)} Silver Quality Gate
              </div>
              <div class="stage-kw">
                Pydantic v2 Contracts • Arabic Numerals • Email/Phone PII Mask • &lt;90% Abort
              </div>
            </div>
            <div class="flow-arrow-h" style="color:#DC2626;">↘</div>
            <div class="stage-box"
                 style="border-color:#FCA5A5; background:#FEF2F2; max-width: 310px;">
              <div class="stage-hdr" style="color:#DC2626;">
                {_svg_icon("alert", "#DC2626", 22)} Silver DLQ
              </div>
              <div class="stage-kw">Quarantines bad rows + JSONB + Error Codes (Zero Loss)</div>
            </div>
          </div>

          <div class="flow-arrow-v">↓</div>

          <div class="star-strip">
            <div>
              <div class="star-left">★ GOLD KIMBALL STAR SCHEMA (PostgreSQL 16)</div>
              <div style="font-size:15px; color:#CBD5E1; margin-top:3px;">
                13 B-Tree / INCLUDE / Partial Indexes • Atomic <code>ON CONFLICT</code> Upserts •
                14% VAT
              </div>
            </div>
            <div class="star-pills">
              <div class="s-pill"><span>fact_sales</span> (963)</div>
              <div class="s-pill"><span>dim_customer</span> (250K)</div>
              <div class="s-pill"><span>dim_product</span> (50)</div>
              <div class="s-pill"><span>dim_date</span> (1,461d)</div>
            </div>
          </div>

          <div class="flow-arrow-v">↓</div>

          <div class="tier-row">
            <div class="stage-box" style="border-color:#6EE7B7; background:#ECFDF5;">
              <div class="stage-hdr" style="color:#047857;">
                {_svg_icon("database", "#047857", 22)} 4 Gold SQL Views
              </div>
              <div class="stage-kw">Daily Sales • 30/60/90d Cohorts • Margin • Price Alerts</div>
            </div>
            <div class="flow-arrow-h" style="color:#059669;">→</div>
            <div class="stage-box" style="border-color:#67E8F9; background:#ECFEFF;">
              <div class="stage-hdr" style="color:#0E7490;">
                {_svg_icon("chart", "#0E7490", 22)} Streamlit BI Portal (:8501)
              </div>
              <div class="stage-kw">4 Interactive Dark-Theme Dashboards + SLA Audit Monitor</div>
            </div>
          </div>
        </div>
      </div>

      <div class="card stack-card" style="border-left: 8px solid #6D28D9;">
        <div class="card-hdr" style="margin-bottom: 10px;">
          <div class="num-badge" style="background:#6D28D9;">05</div>
          <div>
            <div class="card-title">Verified Technology Stack</div>
            <div class="card-sub">Core Runtime, Storage, Testing &amp; DevOps</div>
          </div>
          <div class="icon-pill" style="background:#F5F3FF; margin-left:auto;">
            {_svg_icon("cpu", "#6D28D9", 24)}
          </div>
        </div>
        <div class="badges-wrap">
          {badges_html}
        </div>
      </div>

      <div class="card timeline-card" style="border-left: 8px solid #0891B2;">
        <div class="card-hdr" style="margin-bottom: 8px;">
          <div class="num-badge" style="background:#0891B2;">06</div>
          <div>
            <div class="card-title">Development Roadmap</div>
          </div>
          <div class="icon-pill" style="background:#ECFEFF; margin-left:auto;">
            {_svg_icon("clock", "#0891B2", 22)}
          </div>
        </div>
        <div class="tl-steps">
          <div class="tl-node">
            <div class="m">M1 • OCT</div><div class="t">Planning &amp; KPIs</div>
          </div>
          <div class="tl-arr">→</div>
          <div class="tl-node" style="border-top-color:#6D28D9;">
            <div class="m" style="color:#6D28D9;">M2 • NOV</div>
            <div class="t">ERD &amp; Medallion</div>
          </div>
          <div class="tl-arr">→</div>
          <div class="tl-node" style="border-top-color:#0891B2;">
            <div class="m" style="color:#0891B2;">M3 • NOV</div>
            <div class="t">ETL, Airflow &amp; Docker</div>
          </div>
          <div class="tl-arr">→</div>
          <div class="tl-node" style="border-top-color:#059669;">
            <div class="m" style="color:#059669;">M4 • DEC</div>
            <div class="t">BI Views, QA &amp; CI</div>
          </div>
        </div>
      </div>
    </section>

    <!-- RIGHT COLUMN: 07 KPIs -> 08 FEATURES -> 09 OUTCOMES & FUTURE -->
    <section class="col">
      <div class="card" style="border-left: 8px solid #059669;">
        <div class="card-hdr">
          <div class="num-badge" style="background:#059669;">07</div>
          <div>
            <div class="card-title">Verified Performance KPIs</div>
            <div class="card-sub">Measured Across Live Docker &amp; CI</div>
          </div>
          <div class="icon-pill" style="background:#ECFDF5; margin-left:auto;">
            {_svg_icon("gauge", "#059669", 24)}
          </div>
        </div>
        <div class="kpi-grid">
          <div class="kpi-box" style="background:#EFF6FF; border-color:#93C5FD;">
            <div class="kpi-val" style="color:#1D4ED8;">2m 43s</div>
            <div class="kpi-lbl">End-to-End Runtime</div>
            <div class="kpi-sub">Down from 72+ hrs manual</div>
          </div>
          <div class="kpi-box" style="background:#ECFDF5; border-color:#6EE7B7;">
            <div class="kpi-val" style="color:#059669;">97.44%</div>
            <div class="kpi-lbl">Quality Pass Rate</div>
            <div class="kpi-sub">6,429 corrupt rows in DLQ</div>
          </div>
          <div class="kpi-box" style="background:#F5F3FF; border-color:#C4B5FD;">
            <div class="kpi-val" style="color:#6D28D9;">0.00%</div>
            <div class="kpi-lbl">Duplicates &amp; Errors</div>
            <div class="kpi-sub">0 orphans • 0 VAT mismatches</div>
          </div>
          <div class="kpi-box" style="background:#FFFBEB; border-color:#FCD34D;">
            <div class="kpi-val" style="color:#D97706;">62 / 62</div>
            <div class="kpi-lbl">GitHub CI Tests</div>
            <div class="kpi-sub">94% ETL cov • 0 lint errors</div>
          </div>
        </div>
      </div>

      <div class="card" style="border-left: 8px solid #6D28D9;">
        <div class="card-hdr">
          <div class="num-badge" style="background:#6D28D9;">08</div>
          <div>
            <div class="card-title">Core Engineering Features</div>
            <div class="card-sub">Reliability, Security &amp; Governance</div>
          </div>
          <div class="icon-pill" style="background:#F5F3FF; margin-left:auto;">
            {_svg_icon("shield", "#6D28D9", 24)}
          </div>
        </div>
        <ul class="kw-list">
          <li>
            <span class="bullet-dot" style="background:#6D28D9;"></span>
            <span><strong>Resilience:</strong> HTTP 429 retries, fallback &amp;
              <code>ALL_DONE</code> SLA audit</span>
          </li>
          <li>
            <span class="bullet-dot" style="background:#6D28D9;"></span>
            <span><strong>Governance:</strong> Bilingual cleanup, PII masking &amp; JSONB DLQ</span>
          </li>
          <li>
            <span class="bullet-dot" style="background:#6D28D9;"></span>
            <span><strong>Containers:</strong> 4 Docker services, non-root UID
              <code>50000</code>, pgAdmin</span>
          </li>
        </ul>
      </div>

      <div class="card" style="border-left: 8px solid #059669; flex: 1;">
        <div class="card-hdr">
          <div class="num-badge" style="background:#059669;">09</div>
          <div>
            <div class="card-title">Project Outcomes &amp; Future</div>
            <div class="card-sub">Verified Deliverables &amp; Next Step</div>
          </div>
          <div class="icon-pill" style="background:#ECFDF5; margin-left:auto;">
            {_svg_icon("check_circle", "#059669", 24)}
          </div>
        </div>
        <div class="outcomes-grid">
          <div class="out-pill"><span class="chk">✔</span><span>Working System</span></div>
          <div class="out-pill"><span class="chk">✔</span><span>Star Schema DW</span></div>
          <div class="out-pill"><span class="chk">✔</span><span>4-Screen BI Portal</span></div>
          <div class="out-pill"><span class="chk">✔</span><span>Docker + CI/CD</span></div>
          <div class="out-pill"><span class="chk">✔</span><span>Airflow 7/7 DAG</span></div>
          <div class="out-pill"><span class="chk">✔</span><span>Full SRS &amp; Tests</span></div>
        </div>
        <div class="future-strip">
          Future Upgrade: Vectorized validation + PostgreSQL <code>COPY</code>
          for 5M-row speed &amp; Slack/email alerts
        </div>
      </div>
    </section>

  </main>

  <!-- FOOTER BAR: TEAM + MENTOR + REPO + SCANNABLE QR -->
  <footer class="footer-bar">
    <div class="ftr-team">
      <span class="lbl">TEAM:</span> 1. Bola Gehad Sarofim &nbsp;|&nbsp; 2. Mohammed Ali Abubaker
      <span class="sup">MENTOR &amp; SUPERVISOR:</span> Atta Mohammed
    </div>
    <div class="ftr-right">
      <div class="repo-txt">
        <div class="rlbl">GITHUB REPOSITORY &amp; VERIFIED ARTIFACTS</div>
        <div class="rurl">github.com/BolaGehad/Depi-Graduation-Project</div>
      </div>
      <div class="qr-frame">
        <img src="{qr_uri}" alt="GitHub QR Code">
      </div>
    </div>
  </footer>

</body>
</html>"""

    tmp_html = "/tmp/depi_r4_infographic.html"
    with open(tmp_html, "w", encoding="utf-8") as fh:
        fh.write(html_doc)

    # Render exact 2560 x 1440 crisp PNG via Chrome
    subprocess.run(
        [
            "/usr/bin/google-chrome-stable",
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--window-size=2560,1440",
            "--force-device-scale-factor=1",
            f"--screenshot={OUT_PNG}",
            f"file://{tmp_html}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    with Image.open(OUT_PNG) as im:
        w, h = im.size

    # Package as a single 16:9 PowerPoint slide ready for PowerPoint / Google Slides
    prs = Presentation()
    prs.slide_width = Inches(13.333333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(
        OUT_PNG, Inches(0), Inches(0), width=Inches(13.333333), height=Inches(7.5)
    )
    prs.save(OUT_PPTX)

    # Export single-page 16:9 PDF via LibreOffice
    subprocess.run(
        [
            "libreoffice",
            "--headless",
            "--convert-to",
            "pdf",
            OUT_PPTX,
            "--outdir",
            OUT_DIR,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"[SUCCESS] Built 2560x1440 Infographic ({w}x{h}):")
    print(f"  PNG : {OUT_PNG}")
    print(f"  PPTX: {OUT_PPTX}")
    print(f"  PDF : {OUT_PDF}")


if __name__ == "__main__":
    build_infographic()
