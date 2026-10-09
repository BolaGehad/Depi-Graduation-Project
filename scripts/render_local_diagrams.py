#!/usr/bin/env python3
"""
scripts/render_local_diagrams.py
Extracts and renders all PlantUML and Mermaid diagrams from docs/
into docs/assets/diagrams/ with high resolution and transparent background.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = BASE_DIR / "docs"
OUTPUT_DIR = DOCS_DIR / "assets" / "diagrams"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PLANTUML_PATTERN = re.compile(r"```plantuml\s*\n(.*?)\n```", re.DOTALL)
MERMAID_PATTERN = re.compile(r"```mermaid\s*\n(.*?)\n```", re.DOTALL)

# Deterministic naming heuristics based on diagram content keywords
def identify_plantuml_name(code: str) -> str:
    if "Peter Chen" in code or "CUSTOMER" in code and "CONTAINS" in code and "PLACES" in code:
        return "chen_erd.png"
    if "UC-01" in code or "usecase" in code:
        return "use_case_diagram.png"
    if "Sequence Diagram" in code or "autonumber" in code and "Airflow Scheduler" in code:
        return "sequence_diagram.png"
    if "BaseExtractor" in code or "RestApiExtractor" in code or "StarSchemaTransformer" in code:
        return "class_diagram.png"
    if "Ingestion Subsystem" in code or "IExtractor" in code:
        return "component_diagram.png"
    if "postgres-warehouse" in code and "airflow-scheduler" in code and "Docker Engine" in code:
        return "deployment_diagram.png"
    return None

def identify_mermaid_name(code: str, file_stem: str, index: int) -> str:
    # Check specific signatures
    if "gantt" in code:
        return "gantt_chart.png"
    if "Risk Priority Matrix" in code or "quadrantChart" in code and "API Failures" in code:
        return "risk_quadrant.png"
    if "Stakeholder Power vs. Interest Grid" in code:
        return "stakeholder_grid.png"
    if "0.0" in code and "Central E-Commerce" in code:
        return "dfd_level_0.png"
    if "1.0" in code and "Subsystem Process Decomposition" in code or "1.0" in code and "D1: Bronze" in code:
        return "dfd_level_1.png"
    if "2.1" in code and "Schema & Type Coercion" in code or "2.Q" in code:
        return "dfd_level_2.png"
    if "Start Airflow Scheduled Run" in code and "Fork: Parallel Extraction" in code:
        return "activity_diagram.png"
    if "Pipeline Batch Run State Machine" in code or "EXTRACTING --> VALIDATING" in code:
        return "state_machine.png"
    if "Record Lifecycle" in code or "RAW_INGESTED --> Validation_Choice" in code:
        return "record_state_machine.png"
    if "Heterogeneous Ingestion Sources" in code and "PostgreSQL 16" in code:
        return "high_level_architecture.png"
    if "Disparate Sources" in code and "Downstream Serving" in code:
        return "proposal_architecture.png"
    if "E-Commerce Data Bottlenecks" in code:
        return "problem_mindmap.png"
    if "Centralized E-Commerce Data Platform" in code and "Executive Management" in code:
        return "stakeholder_value_tree.png"
    if "Data Extraction Layer" in code and "Bronze Layer" in code:
        return "proposal_pipeline_flow.png"
    if "Phase 1: Project Planning" in code and "Phase 4: Testing" in code:
        return "wbs_phases.png"
    if "Ingestion_Defenses" in code and "Storage_Defenses" in code:
        return "risk_defense_architecture.png"
    if "Disaster Recovery" in code or "scripts/rollback_batch.sh" in code:
        return "disaster_recovery_flow.png"
    if "Engineering & Data Platform Telemetry" in code and "Net Revenue" in code:
        return "kpi_hierarchy.png"
    if "Data Quality" in code and "Execution Latency" in code and "Data Freshness" in code:
        return "kpi_pillars.png"
    if "Batch Processing (Scheduled Micro-Batch)" in code and "Stream Processing" in code:
        return "batch_vs_stream.png"
    if "Bronze Layer (Raw Landing)" in code and "Gold Layer (Dimensional Star Schema)" in code:
        return "medallion_architecture.png"
    if "Dim_Customer" in code and "Fact_Sales" in code:
        return "kimball_star_schema_class.png"
    if "Modern Data Stack" in code or "Apache Airflow 2.x" in code and "Pandas / Polars" in code:
        return "modern_data_stack.png"
    if "US-01" in code and "US-06" in code:
        return "user_stories_tree.png"
    if "Non-Functional Criteria" in code and "P95 Batch Runtime" in code:
        return "nfr_mindmap.png"
    if "1. Conceptual Tier" in code and "3. Physical Tier" in code:
        return "data_modeling_tiers.png"
    if "FACT_SALES" in code and "DIM_CUSTOMER" in code and "erDiagram" in code:
        return "er_star_schema.png"
    if "1NF: Eliminate Repeating Groups" in code and "Kimball Star Schema" in code:
        return "normalization_vs_star.png"
    if "Precision" in code and "Temporal" in code and "JSONB" in code:
        return "storage_optimization.png"
    if "ForeignKeys" in code and "Partial" in code:
        return "indexing_strategy.png"
    if "Design System Tokens" in code and "Typography Hierarchy" in code:
        return "ui_design_tokens.png"
    
    return f"{file_stem}_mermaid_{index}.png"

def render_plantuml(puml_code: str, target_name: str) -> bool:
    temp_puml = OUTPUT_DIR / "temp.puml"
    temp_puml.write_text(puml_code, encoding="utf-8")
    
    cmd = ["plantuml", "-tpng", str(temp_puml), "-o", str(OUTPUT_DIR)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    gen_file = OUTPUT_DIR / "temp.png"
    dest_file = OUTPUT_DIR / target_name
    
    if gen_file.exists():
        if dest_file.exists():
            dest_file.unlink()
        gen_file.rename(dest_file)
        temp_puml.unlink(missing_ok=True)
        print(f" [OK] Rendered (PlantUML): {target_name} ({dest_file.stat().st_size} bytes)")
        return True
    else:
        temp_puml.unlink(missing_ok=True)
        print(f" [FAIL] PlantUML failed for {target_name}: {result.stderr.strip()}", file=sys.stderr)
        return False

def render_mermaid(mmd_code: str, target_name: str) -> bool:
    temp_mmd = OUTPUT_DIR / "temp.mmd"
    temp_mmd.write_text(mmd_code, encoding="utf-8")
    dest_file = OUTPUT_DIR / target_name
    
    cmd = [
        "mmdc",
        "-i", str(temp_mmd),
        "-o", str(dest_file),
        "-b", "white",
        "-s", "2"
    ]
    env = os.environ.copy()
    env["PUPPETEER_EXECUTABLE_PATH"] = "/usr/bin/google-chrome-stable"
    
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    temp_mmd.unlink(missing_ok=True)
    
    if dest_file.exists() and dest_file.stat().st_size > 0:
        print(f" [OK] Rendered (Mermaid) : {target_name} ({dest_file.stat().st_size} bytes)")
        return True
    else:
        print(f" [FAIL] Mermaid failed for {target_name}: {result.stderr.strip()}", file=sys.stderr)
        return False

def main():
    print(f"=== STARTING DIAGRAM EXTRACTION & RENDERING ===")
    print(f"Scanning markdown files in {DOCS_DIR} ...\n")
    
    md_files = sorted(list(DOCS_DIR.rglob("*.md")))
    puml_success = 0
    mmd_success = 0
    total_diagrams = 0
    
    for md_file in md_files:
        if "assets" in str(md_file):
            continue
        content = md_file.read_text(encoding="utf-8")
        file_stem = md_file.stem
        
        # 1. Process PlantUML
        puml_matches = list(PLANTUML_PATTERN.finditer(content))
        for idx, match in enumerate(puml_matches, 1):
            code = match.group(1).strip()
            name = identify_plantuml_name(code) or f"{file_stem}_plantuml_{idx}.png"
            total_diagrams += 1
            if render_plantuml(code, name):
                puml_success += 1
                
        # 2. Process Mermaid
        mmd_matches = list(MERMAID_PATTERN.finditer(content))
        for idx, match in enumerate(mmd_matches, 1):
            code = match.group(1).strip()
            name = identify_mermaid_name(code, file_stem, idx)
            total_diagrams += 1
            if render_mermaid(code, name):
                mmd_success += 1

    print(f"\n=== SUMMARY ===")
    print(f"Total Diagrams Found : {total_diagrams}")
    print(f"PlantUML Rendered    : {puml_success}")
    print(f"Mermaid Rendered     : {mmd_success}")
    print(f"Output Directory     : {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
