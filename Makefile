# ============================================================================
# Makefile: Developer Automation & Container Orchestration CLI
# Project: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
# ============================================================================

.PHONY: help build up down restart logs ps test lint seed-data psql clean trigger-dag dashboard

help:
	@echo "======================================================================"
	@echo "DEPI Capstone Pipeline: Automated Control Center"
	@echo "======================================================================"
	@echo "Available commands:"
	@echo "  make build         - Build custom Airflow ETL Docker container image"
	@echo "  make up            - Launch multi-container stack in detached mode"
	@echo "  make down          - Terminate and remove all project containers"
	@echo "  make restart       - Restart container cluster"
	@echo "  make ps            - Check status of all containers and health checks"
	@echo "  make logs          - Follow aggregated logs from all services"
	@echo "  make seed-data     - Generate synthetic customers, orders & API mock data"
	@echo "  make test          - Execute local pytest suite with coverage report"
	@echo "  make dashboard     - Launch live interactive Streamlit BI Dashboard"
	@echo "  make psql          - Open interactive psql session to PostgreSQL DW"
	@echo "  make trigger-dag   - Unpause and trigger ecommerce_etl_dag in Airflow"
	@echo "  make clean         - Remove temporary files, caches, and logs"
	@echo "======================================================================"

build:
	@echo "==> Building custom ETL Airflow image..."
	docker compose build

up:
	@echo "==> Launching container topology..."
	docker compose up -d
	@echo "==> Airflow Web UI: http://localhost:8080 (admin / admin)"
	@echo "==> pgAdmin Console: http://localhost:5050 (admin@ecommerce.local / admin)"
	@echo "==> PostgreSQL DW:  localhost:5433 (ecommerce_dw / airflow)"

down:
	@echo "==> Shutting down container topology..."
	docker compose down

restart: down up

ps:
	docker compose ps

logs:
	docker compose logs -f

seed-data:
	@echo "==> Generating synthetic seed data in data/raw/..."
	python3 scripts/generate_sample_data.py

test:
	@echo "==> Running automated test suite with pytest..."
	PYTHONPATH=. pytest -v --cov=src/extraction --cov=src/transformation --cov=src/quality --cov=src/loading --cov=src/utils --cov-report=term-missing tests/

dashboard:
	@echo "==> Launching Streamlit Analytical BI Dashboard (Port 8501)..."
	streamlit run src/dashboard/app.py --server.port=8501 --server.address=0.0.0.0

lint:
	@echo "==> Running flake8 code quality checks..."
	flake8 src/ tests/ dags/ scripts/ --max-line-length=100 --ignore=E203,W503 || true

psql:
	docker exec -it postgres-warehouse psql -U airflow -d ecommerce_dw

trigger-dag:
	docker exec -it airflow-scheduler airflow dags unpause ecommerce_etl_dag
	docker exec -it airflow-scheduler airflow dags trigger ecommerce_etl_dag

clean:
	@echo "==> Purging cache, bytecode, and temp logs..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".coverage" -exec rm -rf {} +
	rm -rf logs/*
