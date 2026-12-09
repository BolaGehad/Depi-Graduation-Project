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
        <div class="cover-top-band"></div>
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
            <div class="partner-line">In Strategic Partnership with EYouth Learning Platform</div>
        </div>

        <div class="cover-title-section">
            <div class="doc-kicker">DATA ENGINEERING CAPSTONE — TECHNICAL SYSTEM SPECIFICATION</div>
            <div class="title-rule-top"></div>
            <h1 class="cover-main-title">E-COMMERCE DATA INTEGRATION &amp; ANALYTICS PIPELINE</h1>
            <p class="cover-subtitle">
                Architectural Specification, Relational Medallion Implementation, Data Quality Governance, and End-to-End Verification Report
            </p>
            <div class="title-rule-bottom"></div>
        </div>

        <div class="cover-bottom-section">
            <div class="cover-meta-grid">
                <div class="meta-col">
                    <div class="meta-label">Presented By (Graduation Team)</div>
                    <div class="meta-primary">1. Bola Gehad Sarofim</div>
                    <div class="meta-primary">2. Mohammed Ali Abubaker</div>
                    <div class="meta-secondary">Data Engineering Track Fellows • Cairo, Egypt</div>
                </div>
                <div class="meta-col">
                    <div class="meta-label">Program &amp; Academic Governance</div>
                    <div class="meta-primary">Track: Data Engineering</div>
                    <div class="meta-secondary">Sponsoring Body: MCIT — DEPI</div>
                    <div class="meta-secondary">Executing Partner: EYouth Learning</div>
                </div>
            </div>

            <div class="cover-footer-bar">
                <span>Document Version: 3.0</span>
                <span>Standard: IEEE 830-1998 / ISO 42010</span>
                <span>December 2026</span>
            </div>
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

    /* Formal Print-Ready DEPI Cover Page */
    .cover-page {
        break-after: page;
        page-break-after: page;
        padding: 0;
    }

    .cover-frame {
        min-height: 248mm;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        border: 1.5pt solid #0f2942;
        background: #ffffff;
    }

    .cover-top-band {
        height: 6pt;
        background-color: #0f2942;
        border-bottom: 2pt solid #b45309;
    }

    .cover-logos {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 18pt 24pt 14pt 24pt;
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
        height: 56pt;
        width: auto;
        object-fit: contain;
    }

    .logo-center img {
        height: 26pt;
        width: auto;
        object-fit: contain;
    }

    .logo-right img {
        height: 52pt;
        width: auto;
        object-fit: contain;
    }

    .cover-divider {
        height: 1pt;
        margin: 0 24pt;
        background-color: #cbd5e1;
    }

    .cover-ministry-block {
        text-align: center;
        padding: 16pt 24pt 8pt 24pt;
    }

    .ar-title {
        font-size: 14pt;
        font-weight: 700;
        color: #0f2942;
        margin-bottom: 6pt;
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
        color: #1e3a8a;
        letter-spacing: 0.5pt;
        margin-bottom: 6pt;
    }

    .partner-line {
        font-size: 9pt;
        font-weight: 600;
        color: #475569;
    }

    .cover-title-section {
        margin: 18pt 28pt;
        text-align: center;
    }

    .doc-kicker {
        font-size: 8.5pt;
        font-weight: 700;
        color: #b45309;
        letter-spacing: 1.1pt;
        margin-bottom: 12pt;
    }

    .title-rule-top {
        border-top: 2pt solid #0f2942;
        margin-bottom: 20pt;
    }

    .title-rule-bottom {
        border-bottom: 1pt solid #94a3b8;
        margin-top: 20pt;
    }

    .cover-main-title {
        font-size: 21pt !important;
        color: #0f2942 !important;
        border: none !important;
        background: none !important;
        padding: 0 !important;
        margin: 0 0 12pt 0 !important;
        break-before: auto !important;
        page-break-before: auto !important;
        line-height: 1.25;
        letter-spacing: 0.2pt;
    }

    .cover-subtitle {
        font-size: 10.5pt;
        color: #334155;
        text-align: center !important;
        margin: 0 auto;
        max-width: 88%;
        line-height: 1.5;
    }

    .cover-bottom-section {
        margin-top: auto;
    }

    .cover-meta-grid {
        display: flex;
        justify-content: space-between;
        gap: 24pt;
        margin: 0 24pt 16pt 24pt;
        padding: 14pt 18pt;
        border-top: 1pt solid #cbd5e1;
        border-bottom: 1pt solid #cbd5e1;
        background-color: #f8fafc;
    }

    .meta-col {
        flex: 1;
    }

    .meta-label {
        font-size: 7.5pt;
        font-weight: 700;
        color: #1e3a8a;
        letter-spacing: 0.7pt;
        margin-bottom: 5pt;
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
        color: #334155;
        margin-bottom: 2pt;
    }

    .cover-footer-bar {
        display: flex;
        justify-content: space-between;
        padding: 9pt 24pt;
        background-color: #0f2942;
        color: #f8fafc;
        font-size: 8pt;
        font-weight: 500;
    }

    h1 {
        font-size: 15.5pt;
        color: #0f2942;
        border-bottom: 1.75pt solid #0f2942;
        padding-bottom: 4pt;
        margin-top: 20pt;
        margin-bottom: 11pt;
        break-after: avoid;
        page-break-after: avoid;
    }

    h1.section-start {
        break-before: page;
        page-break-before: always;
        margin-top: 0;
    }

    h2 {
        font-size: 12.5pt;
        color: #1e3a8a;
        border-bottom: 0.75pt solid #cbd5e1;
        padding-bottom: 3pt;
        margin-top: 16pt;
        margin-bottom: 8pt;
        break-after: avoid;
        page-break-after: avoid;
    }

    h3 {
        font-size: 11pt;
        color: #0f766e;
        margin-top: 13pt;
        margin-bottom: 5pt;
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

// Ensure every SECTION and Appendix heading begins at the top of a new page
html = html.replace(/<h1([^>]*)>((?:SECTION\s+\d+:|Appendix:)[\s\S]*?)<\/h1>/gi, (m, attrs, inner) => {
    if (/class="/i.test(attrs)) {
        return `<h1${attrs.replace(/class="([^"]*)"/i, 'class="$1 section-start"')}>${inner}</h1>`;
    }
    return `<h1${attrs} class="section-start">${inner}</h1>`;
});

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
        headerTemplate: `<div></div>`,
        footerTemplate: `
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 8pt; width: 100%; padding: 0 15mm; text-align: right; color: #475569;">
                <span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
            </div>
        `,
        printBackground: true
    });
    
    await browser.close();
    console.log(`[SUCCESS] Master Academic PDF generated at:\n${OUTPUT_PDF}`);
})();
