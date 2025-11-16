import duckdb
import os

# Create database file
db_path = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
conn = duckdb.connect(db_path)

# Base path to data
base_path = r'C:\Users\Salen Nhean\Downloads\antm\antm\data'

print("Creating DuckDB database and loading Parquet files...")
print("="*80)

# Define all parquet files and their corresponding table names
parquet_tables = {
    'customer': 'customer.parquet',
    'customer_address': 'customer_address.parquet',
    'customer_demographics': 'customer_demographics.parquet',
    'household_demographics': 'household_demographics.parquet',
    'income_band': 'income_band.parquet',
    'store_sales': 'store_sales.parquet',
    'store_returns': 'store_returns.parquet',
    'web_sales': 'web_sales.parquet',
    'catalog_sales': 'catalog_sales.parquet',
    'item': 'item.parquet',
    'inventory': 'inventory.parquet',
    'store': 'store.parquet',
    'warehouse': 'warehouse.parquet',
    'date_dim': 'date_dim.parquet',
    'promotion': 'promotion.parquet',
    'reason': 'reason.parquet'
}

# Load each parquet file into a table
for table_name, file_name in parquet_tables.items():
    file_path = os.path.join(base_path, file_name)
    if os.path.exists(file_path):
        print(f"Loading {table_name}...", end=" ")
        try:
            conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM read_parquet('{file_path}')")
            row_count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            print(f"OK - {row_count:,} rows")
        except Exception as e:
            print(f"ERROR: {e}")
    else:
        print(f"Skipping {table_name} - file not found")

print("\n" + "="*80)
print("Base tables created successfully!")
print("="*80)

# Show all tables
print("\nTables in database:")
tables = conn.execute("SHOW TABLES").fetchall()
for table in tables:
    print(f"  - {table[0]}")

conn.close()
print(f"\nDatabase saved to: {db_path}")
