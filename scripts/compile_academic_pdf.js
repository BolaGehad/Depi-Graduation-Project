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

// Strip out Pandoc's default style block entirely to prevent 'max-width: 36em' constraint
html = html.replace(/<style>[\s\S]*?<\/style>/i, '');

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
        color: #0d47a1;
        font-weight: 700;
        break-after: avoid;
        page-break-after: avoid;
    }

    h1 {
        font-size: 18pt;
        border-bottom: 2px solid #0d47a1;
        padding-bottom: 5px;
        margin-top: 24pt;
        margin-bottom: 14pt;
        break-before: page;
        page-break-before: page;
    }

    /* Prevent page break before the title or executive summary */
    body > h1:first-of-type,
    header > h1:first-of-type {
        break-before: auto !important;
        page-break-before: auto !important;
    }

    h2 {
        font-size: 13.5pt;
        color: #1565c0;
        border-bottom: 1px solid #e0e0e0;
        padding-bottom: 3px;
        margin-top: 18pt;
        margin-bottom: 10pt;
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
        background-color: #f1f5f9;
        color: #0f172a;
        font-weight: 600;
    }

    tr:nth-child(even) td {
        background-color: #f8fafc;
    }

    code {
        font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, Courier, monospace;
        font-size: 8.5pt;
        background-color: #f1f5f9;
        padding: 1.5pt 3pt;
        border-radius: 3px;
        color: #b91c1c;
    }

    pre {
        font-family: "SFMono-Regular", Consolas, "Liberation Mono", Menlo, Courier, monospace;
        font-size: 8pt;
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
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
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 8pt; width: 100%; padding: 0 15mm; display: flex; justify-content: space-between; color: #64748b; border-bottom: 0.5px solid #cbd5e1; padding-bottom: 3px;">
                <span>Digital Egypt Pioneers Initiative (DEPI) — Capstone Specification</span>
                <span>System Design & Architecture Specification</span>
            </div>
        `,
        footerTemplate: `
            <div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; font-size: 8pt; width: 100%; padding: 0 15mm; display: flex; justify-content: space-between; color: #64748b; border-top: 0.5px solid #cbd5e1; padding-top: 3px;">
                <span>E-Commerce Data Integration & Analytics Pipeline</span>
                <span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
            </div>
        `,
        printBackground: true
    });
    
    await browser.close();
    console.log(`[SUCCESS] Master Academic PDF generated at:\n${OUTPUT_PDF}`);
})();
