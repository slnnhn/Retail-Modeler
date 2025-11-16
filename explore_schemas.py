import duckdb
import os

# Connect to DuckDB
conn = duckdb.connect(':memory:')

# Base path to data
base_path = r'C:\Users\Salen Nhean\Downloads\antm\antm\data'

# List of parquet files to explore
parquet_files = [
    'customer.parquet',
    'customer_address.parquet',
    'customer_demographics.parquet',
    'household_demographics.parquet',
    'store_sales.parquet',
    'store_returns.parquet',
    'web_sales.parquet',
    'catalog_sales.parquet',
    'item.parquet',
    'inventory.parquet',
    'store.parquet',
    'warehouse.parquet',
    'date_dim.parquet',
    'promotion.parquet',
    'reason.parquet',
    'income_band.parquet'
]

for file in parquet_files:
    file_path = os.path.join(base_path, file)
    if os.path.exists(file_path):
        print(f"\n{'='*80}")
        print(f"Schema for: {file}")
        print(f"{'='*80}")
        try:
            result = conn.execute(f"DESCRIBE SELECT * FROM read_parquet('{file_path}')").fetchall()
            for row in result:
                print(f"  {row[0]:<30} {row[1]:<20} {row[2]}")

            # Get row count
            count = conn.execute(f"SELECT COUNT(*) FROM read_parquet('{file_path}')").fetchone()[0]
            print(f"\nTotal rows: {count:,}")

            # Sample first row
            print("\nSample row:")
            sample = conn.execute(f"SELECT * FROM read_parquet('{file_path}') LIMIT 1").fetchone()
            if sample:
                for i, col in enumerate(result):
                    print(f"  {col[0]}: {sample[i]}")
        except Exception as e:
            print(f"Error reading {file}: {e}")

conn.close()
