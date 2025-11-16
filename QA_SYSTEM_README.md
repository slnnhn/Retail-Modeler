# Natural Language Q&A System

Intelligent question-answering interface with hybrid SQL (DuckDB) + Vector Search (LanceDB) routing and answer generation.

## Overview

The Q&A system provides a natural language interface to query both structured data (DuckDB) and unstructured documents (LanceDB), automatically routing questions to the appropriate backend and combining results into coherent answers with full provenance.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│               Natural Language Q&A System                    │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  USER QUESTION                                               │
│       ↓                                                      │
│  ┌──────────────────┐                                       │
│  │ Intent Classifier│                                       │
│  │  SQL / DOC / HYB │                                       │
│  └────────┬─────────┘                                       │
│           │                                                  │
│     ┌─────┴──────┬────────────┐                            │
│     ↓            ↓            ↓                             │
│  ┌─────┐    ┌─────────┐  ┌────────┐                       │
│  │ SQL │    │ DOCUMENT│  │ HYBRID │                       │
│  │Query│    │ Retriev.│  │ (Both) │                       │
│  └──┬──┘    └────┬────┘  └───┬────┘                       │
│     │            │            │                             │
│     ↓            ↓            ↓                             │
│  ┌──────────────────────────────┐                          │
│  │   Answer Generator           │                          │
│  │  - Natural language response │                          │
│  │  - Provenance tracking       │                          │
│  │  - Next action suggestions   │                          │
│  └──────────────┬───────────────┘                          │
│                 ↓                                            │
│           FINAL ANSWER                                      │
│           + Evidence                                        │
│           + Recommendations                                 │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

## Query Types

### 1. SQL Queries

**When Used:** Questions about structured metrics, aggregations, counts, trends

**Examples:**
- "What is the total revenue?"
- "Show me the top 5 customers by lifetime value"
- "How does revenue break down by channel?"
- "How many customers do we have?"

**Process:**
1. Classify intent → SQL
2. Pattern match question to SQL template
3. Execute DuckDB query
4. Format results as natural language

**Sample Output:**
```
QUESTION: What is the total revenue?

Classified as: sql (confidence: 0.80)

ANSWER:
Total revenue across all orders:
  - total_revenue: $1,910,867,362.09
  - total_orders: 613,773
  - unique_customers: 102,890
  - avg_order_value: $3,113.31

PROVENANCE:
  - SQL Query: SELECT SUM(total_amount) as total_revenue...

SUGGESTED NEXT ACTIONS:
  - View detailed breakdown
  - Filter by specific criteria
  - Export to CSV
```

### 2. Document Queries

**When Used:** Questions about specific documents, receipts, invoices, tickets

**Examples:**
- "Find receipts for electronics purchases"
- "Show me customer service complaints about product quality"
- "Find purchase orders from supplier XYZ"
- "What shipping manifests mention delayed delivery?"

**Process:**
1. Classify intent → DOCUMENT
2. Generate query embedding
3. Search relevant LanceDB tables
4. Return top-k matching chunks

**Sample Output:**
```
QUESTION: Find receipts for electronics purchases

Classified as: document (confidence: 0.80)

ANSWER:
Found 5 relevant documents:

1. sales_receipts_2018-02-11_STORE5_45205 (page 1, 99.7% match)
   Store 5 Receipt #: 45205, Date: 2018-02-11
   Items: Electronics - Television, Camera...

2. sales_receipts_2018-01-17_STORE5_28953 (page 1, 99.5% match)
   Store 5 Receipt #: 28953, Date: 2018-01-17
   Items: Home Electronics - Laptop...

PROVENANCE:
  - docs_sales_receipts:sales_receipts_2018-02-11_STORE5_45205:page1
  - docs_sales_receipts:sales_receipts_2018-01-17_STORE5_28953:page1

SUGGESTED NEXT ACTIONS:
  - View full document
  - Find related documents
  - Search similar issues
```

### 3. Hybrid Queries

**When Used:** Questions requiring both structured data and document context

**Examples:**
- "Why did conversions drop last month?" (SQL + logs)
- "Tell me about order #12345" (SQL order data + receipt PDF)
- "Explain customer complaints in Q2" (SQL metrics + tickets)
- "What happened with the electronics promotion?" (SQL sales + promo docs)

**Process:**
1. Classify intent → HYBRID
2. Execute SQL query for structured facts
3. Retrieve relevant document chunks
4. Combine into unified answer

**Sample Output:**
```
QUESTION: Tell me about order STORE-41302

Classified as: hybrid (confidence: 0.80)

ANSWER:
Structured Data:
  Order ID: STORE-41302
  Date: 2019-01-04
  Channel: store
  Total: $281,563.02
  Customer: Alex Kramer (akramer684@email.com)

Related Documents:
1. Receipt #41302: 5 items purchased at Store 5
   Electronics department, applied 15% discount code
2. Customer service ticket CS-41305:
   Follow-up inquiry about product warranty

PROVENANCE:
  - SQL: 1 rows from golden_orders
  - docs_sales_receipts:receipt_41302:page1
  - logs_cs_ticket:ticket_41305:page1

SUGGESTED NEXT ACTIONS:
  - Deep dive into structured data
  - Review related documents
  - Export combined report
```

## Intent Classification

The system uses keyword-based classification to determine query type:

### SQL Indicators
```python
sql_keywords = [
    'total', 'sum', 'count', 'average', 'revenue', 'sales', 'orders',
    'customers', 'how many', 'top', 'bottom', 'highest', 'lowest',
    'by channel', 'by store', 'by date', 'trend', 'growth',
    'segment', 'compare', 'metrics'
]
```

### Document Indicators
```python
doc_keywords = [
    'receipt', 'invoice', 'document', 'pdf', 'show me', 'find',
    'purchase order', 'manifest', 'catalog', 'report',
    'ticket', 'complaint', 'issue', 'problem', 'log'
]
```

### Hybrid Indicators
```python
hybrid_keywords = [
    'why', 'explain', 'what happened', 'investigation', 'analyze',
    'tell me about', 'details', 'context', 'background'
]
```

**Classification Logic:**
1. Count keyword matches for each category
2. Hybrid takes precedence if multiple categories match
3. Otherwise, highest scoring category wins
4. Confidence score based on match strength
5. Default to HYBRID for ambiguous questions

## SQL Query Templates

The system maps common question patterns to SQL queries:

### Total Revenue
```sql
SELECT
    SUM(total_amount) as total_revenue,
    COUNT(DISTINCT order_id) as total_orders,
    COUNT(DISTINCT golden_customer_id) as unique_customers,
    ROUND(AVG(total_amount), 2) as avg_order_value
FROM golden_orders
```

### Channel Breakdown
```sql
SELECT
    order_channel,
    COUNT(*) as order_count,
    ROUND(SUM(total_amount), 2) as total_revenue,
    ROUND(AVG(total_amount), 2) as avg_order_value
FROM golden_orders
GROUP BY order_channel
ORDER BY total_revenue DESC
```

### Top Customers
```sql
SELECT
    golden_customer_id,
    full_name,
    email,
    city,
    state,
    total_orders,
    ROUND(total_revenue, 2) as total_revenue,
    ROUND(lifetime_value, 2) as lifetime_value
FROM golden_customers
ORDER BY lifetime_value DESC
LIMIT {N}
```

### Duplicate Detection
```sql
SELECT
    COUNT(*) as duplicate_clusters,
    SUM(cluster_size) as total_duplicates,
    ROUND(AVG(cluster_size), 1) as avg_cluster_size,
    MAX(cluster_size) as largest_cluster
FROM customer_identity_clusters
```

## Document Retrieval Strategy

### Table Selection

Based on question keywords, the system selects relevant LanceDB tables:

| Keywords | Tables Searched |
|----------|-----------------|
| receipt, purchase, sales | docs_sales_receipts, docs_purchase_orders |
| manifest, shipping, delivery | docs_shipping_manifests |
| complaint, ticket, issue | logs_cs_ticket |
| catalog, product | docs_product_catalogs |
| (no match) | All docs_* tables |

### Similarity Search

1. Generate query embedding (384-dim vector)
2. Search selected tables with cosine similarity
3. Retrieve top-k chunks (default k=5)
4. Sort by relevance score
5. Extract provenance (table:doc_id:page)

## Answer Generation

### SQL Answer Format
```
{summary}:
  - metric_1: value_1
  - metric_2: value_2
  - metric_3: value_3
```

### Document Answer Format
```
Found {N} relevant documents:

1. {doc_id} (page {page}, {similarity}% match)
   {text_preview}...

2. {doc_id} (page {page}, {similarity}% match)
   {text_preview}...
```

### Hybrid Answer Format
```
Structured Data:
  {sql_answer}

Related Documents:
  1. {doc_id}: {text_preview}...
  2. {doc_id}: {text_preview}...
```

## Provenance Tracking

Every answer includes full provenance for transparency and verification:

**SQL Provenance:**
- SQL query text
- Tables queried
- Row count returned

**Document Provenance:**
- LanceDB table name
- Document ID
- Page number
- Similarity score

**Format:** `{table}:{doc_id}:page{page_num}`

**Example:**
```
PROVENANCE:
  - SQL: 1 rows from golden_orders
  - docs_sales_receipts:receipt_2018-01-05_STORE5:page1
  - logs_cs_ticket:CS-12345:page1
```

## Next Action Suggestions

The system suggests contextual follow-up actions:

**SQL Actions:**
- View detailed breakdown
- Filter by specific criteria
- Export to CSV
- Compare time periods

**Document Actions:**
- View full document
- Find related documents
- Search similar issues
- Link to customer profile

**Hybrid Actions:**
- Deep dive into structured data
- Review related documents
- Export combined report
- Create investigation dashboard

## Usage Examples

### Python API

```python
from qa_system import ask

# Simple query
answer = ask("What is the total revenue?")
print(answer.answer_text)

# Access structured data
if answer.structured_data:
    print(answer.structured_data.data)

# Access documents
if answer.document_data:
    for chunk in answer.document_data.chunks:
        print(chunk['text'])

# Check provenance
for source in answer.provenance:
    print(source)
```

### Interactive Demo

```bash
python qa_system.py
```

Runs 6 demo queries showing all three query types.

### Custom Queries

```python
from qa_system import ask, classify_intent

# Check how a question would be classified
intent = classify_intent("Show me high-value customer complaints")
print(f"Type: {intent.query_type}, Confidence: {intent.confidence}")

# Get answer
answer = ask("Show me high-value customer complaints")
```

## Performance

| Operation | Latency | Notes |
|-----------|---------|-------|
| Intent classification | <10ms | Keyword matching |
| SQL query execution | 50-200ms | On 613K orders |
| Document retrieval | 100-300ms | On 86K vectors |
| Hybrid query | 200-400ms | Combined |
| Answer generation | <50ms | Formatting |

**Total E2E:** 100-500ms depending on query type

## Extending the System

### Add New SQL Templates

```python
def execute_sql_query(question: str) -> StructuredResult:
    # Add new pattern
    if 'your new pattern' in question_lower:
        sql = """
            YOUR SQL QUERY HERE
        """
        summary = "Description of results"
```

### Add New Document Tables

```python
def retrieve_documents(question: str, top_k: int = 5) -> DocumentResult:
    # Add new table mapping
    if 'your keyword' in question_lower:
        tables_to_search.append('your_new_table')
```

### Enhance Classification

```python
def classify_intent(question: str) -> QueryIntent:
    # Add new keywords
    sql_keywords.extend(['your', 'new', 'keywords'])

    # Add custom logic
    if custom_condition:
        return QueryIntent(
            query_type=QueryType.CUSTOM,
            confidence=0.9,
            reasoning="Your reasoning"
        )
```

## Integration Possibilities

### Web API

Wrap in Flask/FastAPI for HTTP endpoints:

```python
from fastapi import FastAPI
from qa_system import ask

app = FastAPI()

@app.post("/ask")
def api_ask(question: str):
    answer = ask(question)
    return {
        "answer": answer.answer_text,
        "type": answer.query_type.value,
        "provenance": answer.provenance,
        "actions": answer.next_actions
    }
```

### Chatbot Interface

Integrate with LLM for conversational experience:

```python
def chat(question: str, conversation_history: List[str]):
    # Get factual answer from Q&A system
    answer = ask(question)

    # Enhance with LLM for natural conversation
    prompt = f"""
    User asked: {question}

    Facts from database: {answer.answer_text}

    Provide a conversational response incorporating these facts.
    """

    return llm.generate(prompt)
```

### Dashboard

Build Streamlit/Gradio UI:

```python
import streamlit as st
from qa_system import ask

st.title("Retail Analytics Q&A")

question = st.text_input("Ask a question:")
if question:
    answer = ask(question)

    st.write(answer.answer_text)

    if answer.structured_data:
        st.dataframe(answer.structured_data.data)

    with st.expander("Provenance"):
        for source in answer.provenance:
            st.write(source)
```

## Demo Queries

The system includes 6 built-in demo queries:

1. **"What is the total revenue?"** → SQL
   - Total revenue, orders, customers, AOV

2. **"Show me the top 5 customers by lifetime value"** → SQL
   - Customer profiles ranked by LTV

3. **"How does revenue break down by channel?"** → SQL
   - Revenue by store/web/catalog

4. **"Find receipts for electronics purchases"** → DOCUMENT
   - Semantic search of sales receipts

5. **"How many duplicate customers were found?"** → SQL
   - Identity resolution statistics

6. **"Show me customer service complaints about product quality"** → DOCUMENT
   - Semantic search of CS tickets

## Future Enhancements

### Short Term
1. Add time-based filtering ("last month", "Q2 2023")
2. Implement query history and favorites
3. Add export functionality (CSV, JSON, PDF)
4. Cache frequent queries

### Medium Term
1. LLM integration for more natural answers
2. Multi-turn conversations with context
3. Query refinement suggestions
4. Visualization generation (charts, graphs)

### Long Term
1. Fine-tune embedding model on retail domain
2. Train SQL generator model (text-to-SQL)
3. Implement relevance feedback
4. Add voice interface

---

**System Status:** Operational
**Query Types:** 3 (SQL, Document, Hybrid)
**SQL Templates:** 7 patterns
**Document Tables:** 10+ searchable
**Average Latency:** 100-500ms
**Classification Accuracy:** ~80% (keyword-based)

**Usage:**
```python
from qa_system import ask
answer = ask("your question here")
print(answer.answer_text)
```
