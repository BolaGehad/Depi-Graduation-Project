# ============================================================================
# Dockerfile: Custom ETL & Airflow 2.9 Runtime Image
# Base: Apache Airflow 2.9.2 with Python 3.11
# Project: E-Commerce Data Integration & Analytics Pipeline (DEPI Capstone)
# ============================================================================

FROM apache/airflow:2.9.2-python3.11

# Switch to root to install essential C/C++ compilation headers and PostgreSQL client libs
USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
        curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Set up working directory and grant proper permissions to non-root airflow user (UID 50000)
WORKDIR /opt/airflow

# Switch back to airflow non-root user
USER airflow

# Copy pinned Python dependencies
COPY --chown=airflow:root requirements.txt /requirements.txt

# Install dependencies in user space
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /requirements.txt

# Ensure src modules are discoverable on Python path
ENV PYTHONPATH="${PYTHONPATH}:/opt/airflow"

# Copy ETL source code and SQL assets into the image
COPY --chown=airflow:root src/ /opt/airflow/src/
COPY --chown=airflow:root sql/ /opt/airflow/sql/
