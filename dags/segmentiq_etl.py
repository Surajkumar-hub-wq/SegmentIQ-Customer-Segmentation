"""Airflow 3 DAG; install warehouse dependencies on workers and mount repository."""
from datetime import datetime, timedelta, timezone
import os
from airflow.sdk import dag, task

@dag(schedule='0 2 * * *',start_date=datetime(2025,1,1,tzinfo=timezone.utc),catchup=False,max_active_runs=1,default_args={'retries':2,'retry_delay':timedelta(minutes=5)})
def segmentiq_daily():
    @task
    def ingest():
        from warehouse.load_postgres import load
        return load(os.environ['SEGMENTIQ_SOURCE'])
    ingest()

segmentiq_daily()
