import duckdb
import os
import glob

# Connect to the database
db_path = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
conn = duckdb.connect(db_path)

# SQL migration directory
sql_dir = r'C:\Users\Salen Nhean\Downloads\antm\sql'

print("Running SQL migrations to create canonical tables...")
print("="*80)

# Get all SQL files in order
sql_files = sorted(glob.glob(os.path.join(sql_dir, '*.sql')))

for sql_file in sql_files:
    file_name = os.path.basename(sql_file)
    print(f"\nExecuting: {file_name}")
    print("-"*80)

    try:
        with open(sql_file, 'r') as f:
            sql = f.read()

        # Execute the SQL
        conn.execute(sql)
        print(f"OK - {file_name} executed successfully")

    except Exception as e:
        print(f"ERROR in {file_name}: {e}")

print("\n" + "="*80)
print("Migration complete!")
print("="*80)

# Show all tables
print("\nAll tables in database:")
tables = conn.execute("SHOW TABLES").fetchall()
for table in tables:
    row_count = conn.execute(f"SELECT COUNT(*) FROM {table[0]}").fetchone()[0]
    print(f"  - {table[0]:<30} {row_count:>10,} rows")

conn.close()
print(f"\nDatabase saved to: {db_path}")
