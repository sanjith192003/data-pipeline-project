from faker import Faker
import pandas as pd, random, pyodbc
from datetime import datetime, timezone
from azure.storage.blob import BlobServiceClient
from sqlalchemy import create_engine, text

fake = Faker()
load_dotenv()
CONN_STR  = os.getenv("AZURE_BLOB_CONN_STR")
CONTAINER = "landing"
SERVER    = "localhost\\SQLEXPRESS"
DATABASE  = "customers_db"

def get_engine():
    connection_url = (
        f"mssql+pyodbc://@{SERVER}/{DATABASE}"
        f"?driver=ODBC+Driver+17+for+SQL+Server"
        f"&trusted_connection=yes"
    )
    return create_engine(connection_url)

def get_pyodbc_connection():
    return pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={SERVER};"
        f"DATABASE={DATABASE};"
        f"Trusted_Connection=yes;"
    )

def upsert_customers(n=50):
    tiers  = ["bronze", "silver", "gold", "platinum"]
    now    = datetime.now(timezone.utc).replace(tzinfo=None)
    conn   = get_pyodbc_connection()
    cursor = conn.cursor()

    for _ in range(n):
        cid = fake.uuid4()
        cursor.execute("""
            MERGE INTO customers AS target
            USING (SELECT ? AS customer_id) AS source
            ON target.customer_id = source.customer_id
            WHEN MATCHED THEN
                UPDATE SET
                    name       = ?,
                    email      = ?,
                    region     = ?,
                    tier       = ?,
                    updated_at = ?
            WHEN NOT MATCHED THEN
                INSERT (customer_id, name, email, region, tier, updated_at)
                VALUES (?, ?, ?, ?, ?, ?);
        """,
        cid,
        fake.name(), fake.email(), fake.state(), random.choice(tiers), now,
        cid, fake.name(), fake.email(), fake.state(), random.choice(tiers), now
        )

    conn.commit()
    conn.close()
    print(f"Upserted {n} rows into SQL Server customers_db")

def upload_new_rows_to_blob():
    engine = get_engine()
    query  = """
        SELECT * FROM customers
        WHERE updated_at >= DATEADD(MINUTE, -15, SYSUTCDATETIME())
    """
    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn)

    if df.empty:
        print("No new rows to upload")
        return

    blob_path = f"sqlsrv1/customers_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M')}.csv"
    client    = BlobServiceClient.from_connection_string(CONN_STR)
    blob      = client.get_blob_client(container=CONTAINER, blob=blob_path)
    blob.upload_blob(df.to_csv(index=False), overwrite=True)
    print(f"Uploaded {len(df)} customers → {blob_path}")

if __name__ == "__main__":
    upsert_customers(500)
    upload_new_rows_to_blob()
