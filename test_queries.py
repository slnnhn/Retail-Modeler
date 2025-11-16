"""Test script to verify query handlers work"""
import duckdb
from query_handlers import route_question

# Connect to database
conn = duckdb.connect('antm_retail.duckdb')

# Test questions
test_questions = [
    "Which product had the highest sales in 2019?",
    "How much did our net profit increase from 2021 to 2022?",
    "What was our most popular category in 2023?",
    "How many unique stores are there?",
    "Show me the top 10 customers",
]

print("Testing Query Handlers...\n")
print("=" * 80)

for question in test_questions:
    print(f"\nQuestion: {question}")
    print("-" * 80)

    result, error = route_question(question, conn)

    if error:
        print(f"ERROR: {error}")
    elif result is not None and not result.empty:
        print("SUCCESS! Result:")
        print(result.to_string())
    else:
        print("No results found")

    print("-" * 80)

conn.close()
print("\nTest complete!")
