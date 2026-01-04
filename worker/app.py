import os
import json
import sys
from google.cloud import pubsub_v1, bigquery
import requests
import psycopg2  # example DB client

# ---------High‑level flow---------

# PROJECT_ID = "your-project-id"
# TOPIC_ID = "your-topic-id"
bq_client = bigquery.Client()

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        dbname=os.getenv("PGDATABASE", "mydb"),
        user=os.getenv("PGUSER", "myuser"),
        password=os.getenv("PGPASSWORD", "mypassword"),
        port=int(os.getenv("PGPORT", "5432")),
    )

def call_api(payload):
    resp = requests.post("https://localhost:8500/api", json=payload, timeout=10)
    resp.raise_for_status()
    return resp.json()

def callBQ():
     #2. run BigQuery
    query = f"SELECT id, col1, col2 FROM `project.dataset.table` WHERE some_col = @param"
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("param", "STRING", params)]
    )
    query_job = bq_client.query(query, job_config=job_config)
    rows = query_job.result()  # iterator over rows

def save_result(conn, item_id, result):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO results (item_id, result_json) VALUES (%s, %s)",
            (item_id, json.dumps(result)),
        )
    conn.commit()


def publish_message(publisher, topic_path, payload: dict):
    data = json.dumps(payload).encode("utf-8")
    future = publisher.publish(topic_path, data)
    future.result()


def main():

    conn = get_db_connection()

    try:
        #Get all files details and loop
        files = callBQ()
        for file in files:
            filename = file["filename"]
            retentionbucket = file["retentionbucket"]
            interactionid = file["interactionid"]

            result = call_api(retentionbucket, filename)
            #Save to Postgres
            save_result(conn, file, result)
            print("processed interactionid= {interactionid}")

        # 5. When loop is done, app can stop
        print("All items processed, exiting.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
