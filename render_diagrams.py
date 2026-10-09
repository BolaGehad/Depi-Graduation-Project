import os
import re
import subprocess
from pathlib import Path

DOCS_DIR = Path("docs")
OUTPUT_DIR = Path("docs/assets/diagrams")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PLANTUML_PATTERN = re.compile(r"```plantuml\s*\n(.*?)\n```", re.DOTALL)
MERMAID_PATTERN = re.compile(r"```mermaid\s*\n(.*?)\n```", re.DOTALL)

counter = 1

for md_file in DOCS_DIR.rglob("*.md"):
    if "assets" in str(md_file):
        continue
    content = md_file.read_text(encoding="utf-8")

    # 1. تصيير PlantUML محلياً عبر أداة النظام
    for match in PLANTUML_PATTERN.finditer(content):
        code = match.group(1).strip()
        puml_file = OUTPUT_DIR / f"temp_{counter}.puml"
        png_name = f"{md_file.stem}_plantuml_{counter}.png"
        puml_file.write_text(code, encoding="utf-8")

        subprocess.run(
            ["plantuml", "-tpng", str(puml_file), "-o", str(OUTPUT_DIR)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if (OUTPUT_DIR / f"temp_{counter}.png").exists():
            (OUTPUT_DIR / f"temp_{counter}.png").replace(OUTPUT_DIR / png_name)
            print(f" [OK] Rendered (PlantUML): {png_name}")
        puml_file.unlink(missing_ok=True)
        counter += 1

    # 2. تصيير Mermaid محلياً عبر mmdc
    for match in MERMAID_PATTERN.finditer(content):
        code = match.group(1).strip()
        mmd_file = OUTPUT_DIR / f"temp_{counter}.mmd"
        png_name = f"{md_file.stem}_mermaid_{counter}.png"
        mmd_file.write_text(code, encoding="utf-8")

        res = subprocess.run(
            ["mmdc", "-i", str(mmd_file), "-o", str(OUTPUT_DIR / png_name)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if res.returncode == 0:
            print(f" [OK] Rendered (Mermaid): {png_name}")
        mmd_file.unlink(missing_ok=True)
        counter += 1

print("\n اكتمل توليد الصور محلياً داخل: docs/assets/diagrams/")