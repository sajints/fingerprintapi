import os
import json
import sys
from google.cloud import pubsub_v1, bigquery
import requests
import psycopg2  # example DB client
from google.cloud import storage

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

def getfile(bucket_name, blob_name):
    """Write and read a blob from GCS using file-like IO"""
    # The ID of your GCS bucket
    # bucket_name = "your-bucket-name"

    # The ID of your new GCS object
    # blob_name = "storage-object-name"

    storage_client = storage.Client()
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    return blob
    # Mode can be specified as wb/rb for bytes mode.
    # See: https://docs.python.org/3/library/io.html

    # with blob.open("r") as f:
    #     print(f.read())

def call_api(retentionbucket, filename):
    filepath = getfile(retentionbucket, filename)
    with open(filepath, 'rb') as f:
        files = {'file1': f}  # 'file' = field name expected by API
        resp = requests.post("https://localhost:8005/saveaudio", files=files, timeout=10)
        resp.raise_for_status()
        return resp.json()

def callBQ():
     #2. run BigQuery
    query = f"SELECT id FROM `project.dataset.table`"
    job_config=None
    # job_config = bigquery.QueryJobConfig(
    #     query_parameters=[bigquery.ScalarQueryParameter("param", "STRING", params)]
    # )
    query_job = bq_client.query(query) #, job_config=job_config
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
    except Exception as e:
        print(f"Error: {e}")
        return []
    finally:
        conn.close()


if __name__ == "__main__":
    main()
    sys.exit(0)
