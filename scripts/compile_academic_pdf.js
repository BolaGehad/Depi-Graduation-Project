const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const puppeteer = require('/home/panpo/.local/lib/node_modules/@mermaid-js/mermaid-cli/node_modules/puppeteer');

const PROJECT_DIR = path.resolve(__dirname, '..');
const DOCS_DIR = path.join(PROJECT_DIR, 'docs');
const INPUT_MD = path.join(DOCS_DIR, 'OFFICIAL_CAPSTONE_SRS_AND_ARCHITECTURE_DOCUMENT.md');
const TEMP_HTML = path.join('/tmp', 'master_srs_academic.html');
const OUTPUT_PDF = path.join(DOCS_DIR, 'DEPI_Capstone_System_Design_Specification.pdf');

console.log('=== Step 1: Converting Markdown to Standalone HTML with Pandoc ===');
execSync(`pandoc "${INPUT_MD}" -f markdown+smart+raw_html+tex_math_dollars -t html5 --standalone -o "${TEMP_HTML}"`, { stdio: 'inherit' });

console.log('=== Step 2: Post-processing HTML with Academic Print CSS & Landscape Figures ===');
let html = fs.readFileSync(TEMP_HTML, 'utf8');

// Strip Pandoc's default style block and plain title header (replaced by formal DEPI cover page)
html = html.replace(/<style>[\s\S]*?<\/style>/i, '');
html = html.replace(/<header id="title-block-header">[\s\S]*?<\/header>/i, '');

// Load the 3 individual official logos (DEPI, EYouth, MCIT) as Base64 Data URIs
const LOGOS_DIR = path.join(DOCS_DIR, 'assets', 'logos');
function loadLogoDataUri(filename) {
    const fullPath = path.join(LOGOS_DIR, filename);
    if (!fs.existsSync(fullPath)) return '';
    const ext = path.extname(filename).slice(1).toLowerCase();
    const mime = ext === 'svg' ? 'image/svg+xml' : `image/${ext}`;
    const base64 = fs.readFileSync(fullPath).toString('base64');
    return `data:${mime};base64,${base64}`;
}

const depiLogoUri = loadLogoDataUri('depi_logo.png');
const eyouthLogoUri = loadLogoDataUri('eyouth_logo.svg');
const mcitLogoUri = loadLogoDataUri('mcit_logo.png');

const formalCoverHtml = `
<div class="cover-page">
    <div class="cover-frame">
        <div class="cover-top-accent"></div>
        <div class="cover-logos">
            <div class="logo-slot logo-left">
                ${depiLogoUri ? `<img src="${depiLogoUri}" alt="DEPI Logo">` : ''}
            </div>
            <div class="logo-slot logo-center">
                ${eyouthLogoUri ? `<img src="${eyouthLogoUri}" alt="EYouth Logo">` : ''}
            </div>
            <div class="logo-slot logo-right">
                ${mcitLogoUri ? `<img src="${mcitLogoUri}" alt="MCIT Egypt Logo">` : ''}
            </div>
        </div>

        <div class="cover-divider"></div>

        <div class="cover-ministry-block">
            <div class="ar-title">وزارة الاتصالات وتكنولوجيا المعلومات – مبادرة رواد مصر الرقمية</div>
            <div class="en-ministry">MINISTRY OF COMMUNICATIONS AND INFORMATION TECHNOLOGY (MCIT)</div>
            <div class="en-initiative">DIGITAL EGYPT PIONEERS INITIATIVE (DEPI)</div>
            <div class="partner-badge">IN STRATEGIC EXECUTION WITH EYOUTH LEARNING PLATFORM</div>
        </div>

        <div class="cover-title-card">
            <div class="doc-kicker">DATA ENGINEERING CAPSTONE PROJECT — FINAL DEFENSE SPECIFICATION</div>
            <h1 class="cover-main-title">E-COMMERCE DATA INTEGRATION &amp; ANALYTICS PIPELINE</h1>
            <p class="cover-subtitle">
                Architectural Specification, Relational Medallion Implementation, Automated Quality Gates &amp; End-to-End Verification Report
            </p>
        </div>

        <div class="cover-highlights">
            <span class="pill pill-blue">Medallion Architecture (Bronze → Silver → Gold)</span>
            <span class="pill pill-emerald">Apache Airflow 2.9.2</span>
            <span class="pill pill-indigo">PostgreSQL 16 Star Schema</span>
            <span class="pill pill-amber">Streamlit BI Portal</span>
        </div>

        <div class="cover-meta-grid">
            <div class="meta-col">
                <div class="meta-label">PRESENTED BY</div>
                <div class="meta-primary">Bola Gehad Sarofim</div>
                <div class="meta-secondary">Data Engineering Track Fellow</div>
                <div class="meta-link">github.com/BolaGehad/Depi-Graduation-Project</div>
            </div>
            <div class="meta-col">
                <div class="meta-label">PROGRAM &amp; TRACK SUPERVISION</div>
                <div class="meta-primary">Track: Data Engineering</div>
                <div class="meta-secondary">Sponsoring Body: MCIT — DEPI</div>
                <div class="meta-secondary">Executing Partner: EYouth Learning</div>
                <div class="meta-status">Status: 100% Verified &amp; Defense Ready</div>
            </div>
        </div>

        <div class="cover-footer-bar">
            <span>Classification: Official Academic Deliverable</span>
            <span>Standard: IEEE 830 / Kimball Dimensional Architecture</span>
            <span>Cairo, Egypt • December 2026</span>
        </div>
    </div>
</div>
`;

html = html.replace(/<body([^>]*)>/i, `<body$1>\n${formalCoverHtml}`);

// Convert images to base64 Data URIs to eliminate file loading and path issues
const ASSETS_DIR = path.join(DOCS_DIR, 'assets');
const imgRegex = /<img\s+src="assets\/(diagrams|screenshots)\/([^"]+)"([^>]*)>/g;

html = html.replace(imgRegex, (match, subdir, filename, rest) => {
    const fullPath = path.join(ASSETS_DIR, subdir, filename);
    if (fs.existsSync(fullPath)) {
        const ext = path.extname(filename).slice(1);
        const base64 = fs.readFileSync(fullPath).toString('base64');
        return `<img src="data:image/${ext};base64,${base64}" data-filename="${filename}"${rest}>`;
    }
    return match;
});

// Identify the 5 wide landscape figures
const LANDSCAPE_FILES = [
    'component_diagram.png',
    'deployment_diagram.png',
    'chen_erd.png',
    'sequence_diagram.png',
    'class_diagram.png'
];

// Wrap landscape figures and activity diagram in designated containers
const figureRegex = /<figure>[\s\S]*?<img[\s\S]*?data-filename="([^"]+)"[\s\S]*?<\/figure>/g;
html = html.replace(figureRegex, (match, filename) => {
    if (LANDSCAPE_FILES.includes(filename)) {
        return `<div class="landscape-page">${match}</div>`;
    }
    if (filename === 'activity_diagram.png') {
        return `<div class="activity-page">${match}</div>`;
    }
    return `<div class="standard-figure-container">${match}</div>`;
});

// Formal Academic Print CSS styling
const academicStyle = `
<style>
    @page {
        size: A4 portrait;
        margin: 22mm 15mm 22mm 15mm;
    }
    
    @page landscape {
        size: A4 landscape;
        margin: 15mm 15mm 15mm 15mm;
    }

    * {
        box-sizing: border-box;
    }

    html, body {
        width: 100% !important;
        max-width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
        background-color: #ffffff;
        color: #212529;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        font-size: 10pt;
        line-height: 1.55;
    }

    h1, h2, h3, h4, h5, h6 {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
        color: #0f2942;
        font-weight: 700;
        break-after: avoid;
        page-break-after: avoid;
    }

    /* Formal Colorful DEPI Cover Page */
    .cover-page {
        break-after: page;
        page-break-after: page;
        padding: 4mm 0;
    }

    .cover-frame {
        border: 1.5pt solid #1e3a8a;
        border-radius: 8px;
        background: #ffffff;
        overflow: hidden;
        box-shadow: 0 4px 14px rgba(15, 41, 66, 0.08);
    }

    .cover-top-accent {
        height: 7px;
        background: linear-gradient(90deg, #0f2942 0%, #1d4ed8 38%, #059669 72%, #d97706 100%);
    }

    .cover-logos {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 16pt 22pt 12pt 22pt;
        background: linear-gradient(180deg, #f8fafc 0%, #ffffff 100%);
    }

    .logo-slot {
        flex: 1;
        display: flex;
        align-items: center;
    }

    .logo-left { justify-content: flex-start; }
    .logo-center { justify-content: center; }
    .logo-right { justify-content: flex-end; }

    .logo-left img {
        height: 54pt;
        width: auto;
        object-fit: contain;
    }

    .logo-center img {
        height: 26pt;
        width: auto;
        object-fit: contain;
    }

    .logo-right img {
        height: 50pt;
        width: auto;
        object-fit: contain;
    }

    .cover-divider {
        height: 1px;
        margin: 0 22pt;
        background: linear-gradient(90deg, #cbd5e1, #1d4ed8, #cbd5e1);
    }

    .cover-ministry-block {
        text-align: center;
        padding: 18pt 20pt 10pt 20pt;
    }

    .ar-title {
        font-size: 13.5pt;
        font-weight: 700;
        color: #0f2942;
        margin-bottom: 5pt;
        direction: rtl;
    }

    .en-ministry {
        font-size: 9.5pt;
        font-weight: 600;
        color: #334155;
        letter-spacing: 0.6pt;
        margin-bottom: 3pt;
    }

    .en-initiative {
        font-size: 10.5pt;
        font-weight: 700;
        color: #1d4ed8;
        letter-spacing: 0.5pt;
        margin-bottom: 10pt;
    }

    .partner-badge {
        display: inline-block;
        padding: 4pt 12pt;
        border: 1px solid #1e40af;
        border-radius: 4px;
        background-color: #eff6ff;
        color: #1e3a8a;
        font-size: 8pt;
        font-weight: 700;
        letter-spacing: 0.5pt;
    }

    .cover-title-card {
        margin: 18pt 22pt 14pt 22pt;
        padding: 20pt 18pt;
        background: linear-gradient(135deg, #f8fafc 0%, #eff6ff 100%);
        border: 1px solid #bfdbfe;
        border-left: 5px solid #1d4ed8;
        border-radius: 6px;
        text-align: center;
    }

    .doc-kicker {
        font-size: 8.5pt;
        font-weight: 700;
        color: #059669;
        letter-spacing: 1pt;
        margin-bottom: 10pt;
    }

    .cover-main-title {
        font-size: 19pt !important;
        color: #0f2942 !important;
        border: none !important;
        background: none !important;
        padding: 0 !important;
        margin: 0 0 10pt 0 !important;
        break-before: auto !important;
        page-break-before: auto !important;
        line-height: 1.25;
    }

    .cover-subtitle {
        font-size: 10pt;
        color: #475569;
        text-align: center !important;
        margin: 0 auto;
        max-width: 90%;
    }

    .cover-highlights {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 6pt;
        margin: 6pt 22pt 18pt 22pt;
    }

    .pill {
        font-size: 7.8pt;
        font-weight: 600;
        padding: 3.5pt 9pt;
        border-radius: 12px;
    }

    .pill-blue { background: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; }
    .pill-emerald { background: #d1fae5; color: #065f46; border: 1px solid #6ee7b7; }
    .pill-indigo { background: #e0e7ff; color: #3730a3; border: 1px solid #a5b4fc; }
    .pill-amber { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }

    .cover-meta-grid {
        display: flex;
        justify-content: space-between;
        gap: 20pt;
        margin: 10pt 22pt 18pt 22pt;
        padding: 14pt 16pt;
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
    }

    .meta-col {
        flex: 1;
    }

    .meta-label {
        font-size: 7.5pt;
        font-weight: 700;
        color: #1d4ed8;
        letter-spacing: 0.7pt;
        margin-bottom: 6pt;
        text-transform: uppercase;
    }

    .meta-primary {
        font-size: 10.5pt;
        font-weight: 700;
        color: #0f2942;
        margin-bottom: 2pt;
    }

    .meta-secondary {
        font-size: 8.8pt;
        color: #475569;
        margin-bottom: 2pt;
    }

    .meta-link {
        font-size: 8.2pt;
        color: #1d4ed8;
        margin-top: 4pt;
    }

    .meta-status {
        font-size: 8.5pt;
        font-weight: 700;
        color: #059669;
        margin-top: 4pt;
    }

    .cover-footer-bar {
        display: flex;
        justify-content: space-between;
        padding: 9pt 22pt;
        background-color: #0f2942;
        color: #e2e8f0;
        font-size: 7.8pt;
        font-weight: 500;
    }

    h1 {
        font-size: 16.5pt;
        color: #0f2942;
        background: linear-gradient(90deg, #eff6ff 0%, #ffffff 100%);
        border-left: 4px solid #1d4ed8;
        border-bottom: 1.5px solid #bfdbfe;
        padding: 6pt 10pt;
        border-radius: 0 4px 4px 0;
        margin-top: 20pt;
        margin-bottom: 12pt;
        break-before: page;
        page-break-before: page;
    }

    /* Prevent page break before the first content heading after cover */
    .cover-page + h1,
    body > h1:first-of-type,
    header > h1:first-of-type {
        break-before: auto !important;
        page-break-before: auto !important;
    }

    h2 {
        font-size: 13pt;
        color: #1e40af;
        border-bottom: 1.5px solid #dbeafe;
        padding-bottom: 3pt;
        margin-top: 16pt;
        margin-bottom: 8pt;
        break-after: avoid;
        page-break-after: avoid;
    }

    h3 {
        font-size: 11.5pt;
        color: #1976d2;
        margin-top: 14pt;
        margin-bottom: 6pt;
        break-after: avoid;
        page-break-after: avoid;
    }

    h4 {
        font-size: 10.5pt;
        color: #37474f;
        margin-top: 10pt;
        margin-bottom: 4pt;
    }

    p {
        margin-top: 0;
        margin-bottom: 8pt;
        text-align: justify;
    }

    ul, ol {
        margin-top: 0;
        margin-bottom: 8pt;
        padding-left: 20px;
    }

    li {
        margin-bottom: 3pt;
    }

    table {
        width: 100% !important;
        max-width: 100% !important;
        border-collapse: collapse;
        margin-top: 10pt;
        margin-bottom: 14pt;
        font-size: 8.5pt;
        break-inside: avoid;
        page-break-inside: avoid;
    }

    th, td {
        border: 1px solid #cbd5e1;
        padding: 5pt 7pt;
        text-align: left;
        vertical-align: top;
    }

    th {
        background: linear-gradient(135deg, #0f2942 0%, #1e40af 100%);
        color: #ffffff;
        font-weight: 600;
        border-color: #1e3a8a;
    }

    tr:nth-child(even) td {
        background-color: #f8fafc;
    }

    code {
        font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, Courier, monospace;
        font-size: 8.5pt;
        background-color: #eff6ff;
        padding: 1.5pt 4pt;
        border-radius: 3px;
        color: #1e40af;
    }

    pre {
        font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, Courier, monospace;
        font-size: 8pt;
        background-color: #f8fafc;
        border: 1px solid #cbd5e1;
        border-left: 3.5px solid #1d4ed8;
        border-radius: 4px;
        padding: 8pt;
        overflow-x: auto;
        break-inside: avoid;
        page-break-inside: avoid;
        margin-bottom: 10pt;
    }

    pre code {
        background-color: transparent;
        padding: 0;
        color: #1e293b;
    }

    blockquote {
        margin: 10pt 0;
        padding: 6pt 12pt;
        background-color: #f0fdf4;
        border-left: 4px solid #16a34a;
        color: #166534;
        break-inside: avoid;
        page-break-inside: avoid;
    }

    figure {
        margin: 8pt 0;
        padding: 0;
        text-align: center;
        break-inside: avoid;
        page-break-inside: avoid;
    }

    figcaption {
        font-size: 9.5pt;
        font-weight: 600;
        color: #334155;
        margin-top: 6pt;
        margin-bottom: 8pt;
        text-align: center;
    }

    .standard-figure-container {
        width: 100% !important;
        break-inside: avoid;
        page-break-inside: avoid;
        text-align: center;
        margin: 10pt 0;
    }

    .standard-figure-container img {
        display: block;
        margin: 0 auto;
        max-width: 95%;
        max-height: 180mm;
        height: auto;
        object-fit: contain;
        border: 1px solid #e2e8f0;
        border-radius: 4px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }

    /* Dedicated Full-Width Landscape Page Configuration */
    .landscape-page {
        page: landscape;
        break-before: page !important;
        page-break-before: page !important;
        break-after: page !important;
        page-break-after: page !important;
        width: 100% !important;
        max-width: 100% !important;
        margin: 0 !important;
        padding: 4mm 0 0 0 !important;
        text-align: center;
    }

    .landscape-page figure {
        display: block;
        width: 100% !important;
        max-width: 100% !important;
        margin: 0 auto !important;
        text-align: center;
    }

    .landscape-page img {
        display: block;
        margin: 0 auto;
        width: 100% !important;
        max-width: 265mm !important;
        max-height: 165mm !important;
        height: auto;
        object-fit: contain;
        border: 1px solid #cbd5e1;
        border-radius: 4px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    }

    .landscape-page figcaption {
        font-size: 10.5pt;
        font-weight: 700;
        color: #1e293b;
        margin-top: 8pt;
    }

    /* Activity Diagram specific styling: seamless single-page containment */
    .activity-page {
        width: 100% !important;
        break-inside: avoid;
        page-break-inside: avoid;
        text-align: center;
        margin: 8pt auto;
    }

    .activity-page img {
        display: block;
        margin: 0 auto;
        max-width: 88%;
        max-height: 165mm;
        height: auto;
        object-fit: contain;
        border: 1px solid #e2e8f0;
        border-radius: 4px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }

    .activity-page figcaption {
        font-size: 9.5pt;
        font-weight: 600;
        color: #334155;
        margin-top: 6pt;
    }

    hr {
        border: none;
        border-top: 1px solid #e2e8f0;
        margin: 16pt 0;
    }
</style>
`;

html = html.replace('</head>', `${academicStyle}\n</head>`);
fs.writeFileSync(TEMP_HTML, html, 'utf8');

console.log('=== Step 3: Compiling Master Academic PDF with Headless Chrome & Puppeteer ===');
(async () => {
    const browser = await puppeteer.launch({
        executablePath: '/usr/bin/google-chrome-stable',
        headless: 'new',
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    });
    
    const page = await browser.newPage();
    await page.goto(`file://${TEMP_HTML}`, { waitUntil: 'networkidle0' });
    
    await page.pdf({
        path: OUTPUT_PDF,
        preferCSSPageSize: true,
        displayHeaderFooter: true,
        headerTemplate: `
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 8pt; width: 100%; padding: 0 15mm; display: flex; justify-content: space-between; color: #1e3a8a; border-bottom: 1px solid #93c5fd; padding-bottom: 3px;">
                <span style="font-weight: 600;">Digital Egypt Pioneers Initiative (DEPI) — Capstone Specification</span>
                <span>MCIT • EYouth • Data Engineering Track</span>
            </div>
        `,
        footerTemplate: `
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 8pt; width: 100%; padding: 0 15mm; display: flex; justify-content: space-between; color: #475569; border-top: 1px solid #93c5fd; padding-top: 3px;">
                <span>E-Commerce Data Integration &amp; Analytics Pipeline</span>
                <span style="font-weight: 600; color: #1e3a8a;">Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
            </div>
        `,
        printBackground: true
    });
    
    await browser.close();
    console.log(`[SUCCESS] Master Academic PDF generated at:\n${OUTPUT_PDF}`);
})();
