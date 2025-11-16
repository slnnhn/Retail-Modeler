import json
import csv
import os

logs_dir = r'C:\Users\Salen Nhean\Downloads\antm\antm\data\logs'

print("="*80)
print("Exploring Log Files")
print("="*80)

# JSONL files
jsonl_files = [
    'app_events.jsonl',
    'cs_tickets.jsonl',
    'customer_service.jsonl',
    'deletion_requests.jsonl',
    'experiment_events.jsonl',
    'page_performance.jsonl',
    'promo_code_usage.jsonl'
]

print("\n1. JSONL Files")
print("-"*80)
for file in jsonl_files:
    file_path = os.path.join(logs_dir, file)
    if os.path.exists(file_path):
        print(f"\n{file}:")
        with open(file_path, 'r') as f:
            # Read first line
            first_line = f.readline()
            if first_line:
                data = json.loads(first_line)
                print(f"  Keys: {list(data.keys())}")
                print(f"  Sample: {json.dumps(data, indent=2)[:500]}")

            # Count lines
            f.seek(0)
            line_count = sum(1 for _ in f)
            print(f"  Total records: {line_count:,}")

# CSV files
csv_files = [
    'clickstream.csv',
    'email_events.csv',
    'shipping_tracking.csv',
    'web_sessions.csv'
]

print("\n\n2. CSV Files")
print("-"*80)
for file in csv_files:
    file_path = os.path.join(logs_dir, file)
    if os.path.exists(file_path):
        print(f"\n{file}:")
        with open(file_path, 'r') as f:
            reader = csv.reader(f)
            headers = next(reader)
            print(f"  Headers: {headers}")

            # Read first row
            first_row = next(reader, None)
            if first_row:
                print(f"  Sample row:")
                for h, v in zip(headers, first_row):
                    print(f"    {h}: {v}")

            # Count rows
            f.seek(0)
            row_count = sum(1 for _ in f) - 1  # Subtract header
            print(f"  Total records: {row_count:,}")

# Text log files
text_files = [
    'inventory_warnings.txt',
    'operations.log',
    'product_defect_reports.txt',
    'transaction_logs.txt',
    'warehouse_shipments.txt',
    'web_access_logs.txt'
]

print("\n\n3. Text Log Files")
print("-"*80)
for file in text_files:
    file_path = os.path.join(logs_dir, file)
    if os.path.exists(file_path):
        print(f"\n{file}:")
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            # Read first 5 lines
            lines = [f.readline().strip() for _ in range(5)]
            print(f"  First 5 lines:")
            for i, line in enumerate(lines, 1):
                if line:
                    print(f"    {i}. {line[:100]}...")

            # Count lines
            f.seek(0)
            line_count = sum(1 for _ in f)
            print(f"  Total lines: {line_count:,}")
