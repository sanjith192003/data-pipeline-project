from faker import Faker
import pandas as pd, random, pyodbc
from datetime import datetime, timezone
from azure.storage.blob import BlobServiceClient
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
fake = Faker()
load_dotenv()

CONN_STR  = os.getenv("AZURE_BLOB_CONN_STR")
CONTAINER = "landing"
SERVER    = "localhost\\SQLEXPRESS"
DATABASE  = "products_db"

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

def upsert_products(n=50):
    categories = ["electronics", "clothing", "food", "books", "sports"]
    now        = datetime.now(timezone.utc).replace(tzinfo=None)
    conn       = get_pyodbc_connection()
    cursor     = conn.cursor()

    for _ in range(n):
        pid = fake.uuid4()
        cursor.execute("""
            MERGE INTO products AS target
            USING (SELECT ? AS product_id) AS source
            ON target.product_id = source.product_id
            WHEN MATCHED THEN
                UPDATE SET
                    name       = ?,
                    category   = ?,
                    price      = ?,
                    stock      = ?,
                    updated_at = ?
            WHEN NOT MATCHED THEN
                INSERT (product_id, name, category, price, stock, updated_at)
                VALUES (?, ?, ?, ?, ?, ?);
        """,
        pid,
        fake.catch_phrase(), random.choice(categories),
        round(random.uniform(5,1000),2), random.randint(0,500), now,
        pid, fake.catch_phrase(), random.choice(categories),
        round(random.uniform(5,1000),2), random.randint(0,500), now
        )

    conn.commit()
    conn.close()
    print(f"✅ Upserted {n} rows into SQL Server products_db")

def upload_new_rows_to_blob():
    engine = get_engine()
    query  = """
        SELECT * FROM products
        WHERE updated_at >= DATEADD(MINUTE, -15, SYSUTCDATETIME())
    """
    with engine.connect() as conn:
        df = pd.read_sql(text(query), conn)

    if df.empty:
        print("⚠️ No new rows to upload")
        return

    blob_path = f"sqlsrv2/products_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M')}.csv"
    client    = BlobServiceClient.from_connection_string(CONN_STR)
    blob      = client.get_blob_client(container=CONTAINER, blob=blob_path)
    blob.upload_blob(df.to_csv(index=False), overwrite=True)
    print(f"✅ Uploaded {len(df)} products → {blob_path}")

if __name__ == "__main__":
    upsert_products(500)
    upload_new_rows_to_blob()
