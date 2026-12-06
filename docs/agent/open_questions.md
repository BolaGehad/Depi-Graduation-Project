# Open Questions

1. **Churn definition:** The dashboard previously showed a fixed churn-risk customer count, but no inactivity window or churn rule is specified. The live dashboard now omits that metric. What definition and time window should be used?
2. **Regional rollup:** The warehouse has `dim_customer.city`, but no governorate field. The live dashboard groups by city. Should the source data/model add governorate, or should the report remain city-level?
3. **Large local run size:** `data/raw/orders.csv` is about 435 MB and contains 5 million rows. Confirm the expected local full-run dataset size before triggering the DAG; its current task implementations load the CSV in memory.
4. **Live catalog matching:** The fixture contains 50 product IDs while FakeStore's live endpoint may return fewer. Should live products be supplemented from the checked-in fixture, or should the pipeline quarantine/fail orders with unavailable product IDs?
5. **Existing data volume:** The Docker start attempt created an empty `docker_postgres_data` named volume, but the database did not start. Do not delete or reset it. The current view mount is applied only when PostgreSQL initializes an empty database; existing databases need an explicit non-destructive migration.
