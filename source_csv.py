from faker import Faker
import pandas as pd, random, os
from datetime import datetime
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv

load_dotenv()
fake      = Faker()
CONN_STR  = os.getenv("AZURE_BLOB_CONN_STR")
CONTAINER = "landing"

def generate_orders(n=5000):
    statuses = ["placed", "shipped", "delivered", "cancelled"]
    rows = []
    for _ in range(n):
        rows.append({
            "order_id":    fake.uuid4(),
            "customer_id": fake.uuid4(),
            "product_id":  fake.uuid4(),
            "amount":      round(random.uniform(5, 500), 2),
            "status":      random.choice(statuses),
            "region":      fake.state(),
            "created_at":  fake.date_time_this_month().isoformat()
        })
    return pd.DataFrame(rows)

def upload_to_blob(df):
    blob_path = f"csv/orders_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.csv"
    client    = BlobServiceClient.from_connection_string(CONN_STR)
    blob      = client.get_blob_client(container=CONTAINER, blob=blob_path)
    blob.upload_blob(df.to_csv(index=False), overwrite=True)
    print(f"Uploaded {len(df)} rows → {blob_path}")

if __name__ == "__main__":
    df = generate_orders(5000)
    upload_to_blob(df)
