"""
Natural Language Question Answering System
Hybrid SQL (DuckDB) + Vector Search (LanceDB) with intelligent routing
"""

import duckdb
import lancedb
from sentence_transformers import SentenceTransformer
import pandas as pd
import json
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
from enum import Enum

# Configuration
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Initialize
print("Initializing Q&A system...")
duck_conn = duckdb.connect(DUCKDB_PATH)
lance_db = lancedb.connect(LANCEDB_PATH)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')


class QueryType(Enum):
    SQL = "sql"
    DOCUMENT = "document"
    HYBRID = "hybrid"


@dataclass
class QueryIntent:
    query_type: QueryType
    confidence: float
    reasoning: str
    keywords: List[str]


@dataclass
class StructuredResult:
    sql_query: str
    data: pd.DataFrame
    summary: str
    row_count: int


@dataclass
class DocumentResult:
    chunks: List[Dict]
    sources: List[str]
    relevance_scores: List[float]


@dataclass
class Answer:
    question: str
    answer_text: str
    query_type: QueryType
    structured_data: StructuredResult = None
    document_data: DocumentResult = None
    provenance: List[str] = None
    next_actions: List[str] = None


# ============================================================================
# INTENT CLASSIFICATION
# ============================================================================

def classify_intent(question: str) -> QueryIntent:
    """
    Classify user question into SQL, DOCUMENT, or HYBRID query type
    """
    question_lower = question.lower()

    # SQL indicators
    sql_keywords = [
        'total', 'sum', 'count', 'average', 'revenue', 'sales', 'orders',
        'customers', 'how many', 'top', 'bottom', 'highest', 'lowest',
        'by channel', 'by store', 'by date', 'trend', 'growth',
        'segment', 'compare', 'metrics'
    ]

    # Document indicators
    doc_keywords = [
        'receipt', 'invoice', 'document', 'pdf', 'show me', 'find',
        'purchase order', 'manifest', 'catalog', 'report',
        'ticket', 'complaint', 'issue', 'problem', 'log'
    ]

    # Hybrid indicators
    hybrid_keywords = [
        'why', 'explain', 'what happened', 'investigation', 'analyze',
        'tell me about', 'details', 'context', 'background'
    ]

    sql_score = sum(1 for kw in sql_keywords if kw in question_lower)
    doc_score = sum(1 for kw in doc_keywords if kw in question_lower)
    hybrid_score = sum(1 for kw in hybrid_keywords if kw in question_lower)

    total_score = sql_score + doc_score + hybrid_score

    if total_score == 0:
        # Default to hybrid for ambiguous questions
        return QueryIntent(
            query_type=QueryType.HYBRID,
            confidence=0.5,
            reasoning="No strong indicators, defaulting to hybrid",
            keywords=[]
        )

    # Determine primary type
    if hybrid_score > 0 and (sql_score > 0 or doc_score > 0):
        return QueryIntent(
            query_type=QueryType.HYBRID,
            confidence=0.8,
            reasoning="Question requires both structured data and document context",
            keywords=hybrid_keywords
        )
    elif sql_score > doc_score:
        return QueryIntent(
            query_type=QueryType.SQL,
            confidence=min(0.9, 0.6 + (sql_score * 0.1)),
            reasoning="Question maps to structured metrics",
            keywords=sql_keywords
        )
    elif doc_score > sql_score:
        return QueryIntent(
            query_type=QueryType.DOCUMENT,
            confidence=min(0.9, 0.6 + (doc_score * 0.1)),
            reasoning="Question references documents or unstructured data",
            keywords=doc_keywords
        )
    else:
        return QueryIntent(
            query_type=QueryType.HYBRID,
            confidence=0.7,
            reasoning="Balanced indicators suggest hybrid approach",
            keywords=sql_keywords + doc_keywords
        )


# ============================================================================
# SQL QUERY EXECUTION
# ============================================================================

def execute_sql_query(question: str) -> StructuredResult:
    """
    Generate and execute SQL query based on natural language question
    """
    question_lower = question.lower()

    # Pattern matching for common queries
    if 'total revenue' in question_lower or 'total sales' in question_lower:
        sql = """
            SELECT
                SUM(total_amount) as total_revenue,
                COUNT(DISTINCT order_id) as total_orders,
                COUNT(DISTINCT golden_customer_id) as unique_customers,
                ROUND(AVG(total_amount), 2) as avg_order_value
            FROM golden_orders
        """
        summary = "Total revenue across all orders"

    elif 'by channel' in question_lower or 'channel performance' in question_lower:
        sql = """
            SELECT
                order_channel,
                COUNT(*) as order_count,
                ROUND(SUM(total_amount), 2) as total_revenue,
                ROUND(AVG(total_amount), 2) as avg_order_value
            FROM golden_orders
            GROUP BY order_channel
            ORDER BY total_revenue DESC
        """
        summary = "Revenue breakdown by sales channel"

    elif 'top customers' in question_lower or 'best customers' in question_lower:
        limit = 10
        if 'top 5' in question_lower or 'best 5' in question_lower:
            limit = 5
        elif 'top 20' in question_lower:
            limit = 20

        sql = f"""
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
            LIMIT {limit}
        """
        summary = f"Top {limit} customers by lifetime value"

    elif 'customer count' in question_lower or 'how many customers' in question_lower:
        sql = """
            SELECT
                COUNT(*) as total_customers,
                COUNT(CASE WHEN total_orders > 0 THEN 1 END) as active_customers,
                ROUND(AVG(total_orders), 1) as avg_orders_per_customer,
                ROUND(AVG(total_revenue), 2) as avg_revenue_per_customer
            FROM golden_customers
        """
        summary = "Customer count and engagement metrics"

    elif 'order count' in question_lower or 'how many orders' in question_lower:
        sql = """
            SELECT
                COUNT(*) as total_orders,
                COUNT(DISTINCT golden_customer_id) as unique_customers,
                MIN(order_date) as first_order,
                MAX(order_date) as last_order,
                ROUND(SUM(total_amount), 2) as total_value
            FROM golden_orders
        """
        summary = "Order count and date range"

    elif 'duplicates' in question_lower or 'duplicate customers' in question_lower:
        sql = """
            SELECT
                COUNT(*) as duplicate_clusters,
                SUM(cluster_size) as total_duplicates,
                ROUND(AVG(cluster_size), 1) as avg_cluster_size,
                MAX(cluster_size) as largest_cluster
            FROM customer_identity_clusters
        """
        summary = "Customer duplicate detection results"

    else:
        # Default: overall metrics
        sql = """
            SELECT
                (SELECT COUNT(*) FROM golden_customers) as total_customers,
                (SELECT COUNT(*) FROM golden_orders) as total_orders,
                (SELECT ROUND(SUM(total_amount), 2) FROM golden_orders) as total_revenue
        """
        summary = "Overall system metrics"

    # Execute query
    try:
        result_df = duck_conn.execute(sql).df()
        return StructuredResult(
            sql_query=sql,
            data=result_df,
            summary=summary,
            row_count=len(result_df)
        )
    except Exception as e:
        print(f"SQL Error: {e}")
        return StructuredResult(
            sql_query=sql,
            data=pd.DataFrame(),
            summary=f"Error executing query: {e}",
            row_count=0
        )


# ============================================================================
# DOCUMENT RETRIEVAL
# ============================================================================

def retrieve_documents(question: str, top_k: int = 5) -> DocumentResult:
    """
    Retrieve relevant document chunks from LanceDB
    """
    query_vector = embedding_model.encode(question).tolist()

    # Determine which LanceDB tables to search
    question_lower = question.lower()

    tables_to_search = []

    if any(kw in question_lower for kw in ['receipt', 'purchase', 'sales']):
        tables_to_search.extend(['docs_sales_receipts', 'docs_purchase_orders'])
    if any(kw in question_lower for kw in ['manifest', 'shipping', 'delivery']):
        tables_to_search.append('docs_shipping_manifests')
    if any(kw in question_lower for kw in ['complaint', 'ticket', 'issue', 'problem']):
        tables_to_search.append('logs_cs_ticket')
    if any(kw in question_lower for kw in ['catalog', 'product']):
        tables_to_search.append('docs_product_catalogs')

    # If no specific tables identified, search all document tables
    if not tables_to_search:
        tables_to_search = [t for t in lance_db.table_names() if t.startswith('docs_')]

    all_chunks = []

    for table_name in tables_to_search:
        try:
            table = lance_db.open_table(table_name)
            results = table.search(query_vector).limit(top_k).to_list()

            for result in results:
                all_chunks.append({
                    'table': table_name,
                    'doc_id': result.get('doc_id', 'unknown'),
                    'page': result.get('page', 1),
                    'text': result.get('text', ''),
                    'distance': result.get('_distance', 1.0),
                    'similarity': 1 - result.get('_distance', 1.0)
                })
        except Exception as e:
            print(f"Error searching {table_name}: {e}")

    # Sort by similarity
    all_chunks.sort(key=lambda x: x['distance'])
    top_chunks = all_chunks[:top_k]

    sources = [f"{c['table']}:{c['doc_id']}:page{c['page']}" for c in top_chunks]
    scores = [c['similarity'] for c in top_chunks]

    return DocumentResult(
        chunks=top_chunks,
        sources=sources,
        relevance_scores=scores
    )


# ============================================================================
# HYBRID QUERY
# ============================================================================

def execute_hybrid_query(question: str) -> Tuple[StructuredResult, DocumentResult]:
    """
    Execute both SQL and document retrieval, returning combined results
    """
    structured = execute_sql_query(question)
    documents = retrieve_documents(question, top_k=3)

    return structured, documents


# ============================================================================
# ANSWER GENERATION
# ============================================================================

def generate_answer(question: str) -> Answer:
    """
    Main entry point: classify intent, execute queries, generate answer
    """
    # Classify intent
    intent = classify_intent(question)

    print(f"\nClassified as: {intent.query_type.value} (confidence: {intent.confidence:.2f})")
    print(f"Reasoning: {intent.reasoning}")

    # Execute appropriate query type
    if intent.query_type == QueryType.SQL:
        structured = execute_sql_query(question)
        answer_text = generate_sql_answer(question, structured)
        provenance = [f"SQL Query: {structured.sql_query[:100]}..."]
        next_actions = [
            "View detailed breakdown",
            "Filter by specific criteria",
            "Export to CSV"
        ]

        return Answer(
            question=question,
            answer_text=answer_text,
            query_type=QueryType.SQL,
            structured_data=structured,
            provenance=provenance,
            next_actions=next_actions
        )

    elif intent.query_type == QueryType.DOCUMENT:
        documents = retrieve_documents(question)
        answer_text = generate_document_answer(question, documents)
        provenance = documents.sources
        next_actions = [
            "View full document",
            "Find related documents",
            "Search similar issues"
        ]

        return Answer(
            question=question,
            answer_text=answer_text,
            query_type=QueryType.DOCUMENT,
            document_data=documents,
            provenance=provenance,
            next_actions=next_actions
        )

    else:  # HYBRID
        structured, documents = execute_hybrid_query(question)
        answer_text = generate_hybrid_answer(question, structured, documents)
        provenance = [f"SQL: {structured.row_count} rows"] + documents.sources[:3]
        next_actions = [
            "Deep dive into structured data",
            "Review related documents",
            "Export combined report"
        ]

        return Answer(
            question=question,
            answer_text=answer_text,
            query_type=QueryType.HYBRID,
            structured_data=structured,
            document_data=documents,
            provenance=provenance,
            next_actions=next_actions
        )


def generate_sql_answer(question: str, result: StructuredResult) -> str:
    """Generate natural language answer from SQL results"""
    if result.data.empty:
        return f"No data found for: {question}"

    # Format the data as a natural language response
    answer_parts = [result.summary + ":"]

    # Add key metrics
    for col in result.data.columns:
        val = result.data[col].iloc[0] if len(result.data) == 1 else result.data[col].sum()
        if isinstance(val, (int, float)):
            if val > 1000000:
                answer_parts.append(f"  - {col}: ${val:,.2f}M" if val > 1e6 else f"  - {col}: {val:,.0f}")
            else:
                answer_parts.append(f"  - {col}: {val:,.2f}" if '.' in str(val) else f"  - {col}: {val:,}")
        else:
            answer_parts.append(f"  - {col}: {val}")

    return "\n".join(answer_parts)


def generate_document_answer(question: str, result: DocumentResult) -> str:
    """Generate natural language answer from document results"""
    if not result.chunks:
        return f"No relevant documents found for: {question}"

    answer_parts = [f"Found {len(result.chunks)} relevant documents:"]

    for i, chunk in enumerate(result.chunks[:3], 1):
        similarity_pct = chunk['similarity'] * 100
        answer_parts.append(f"\n{i}. {chunk['doc_id']} (page {chunk['page']}, {similarity_pct:.1f}% match)")
        answer_parts.append(f"   {chunk['text'][:150]}...")

    return "\n".join(answer_parts)


def generate_hybrid_answer(question: str, structured: StructuredResult, documents: DocumentResult) -> str:
    """Generate combined answer from SQL and document results"""
    answer_parts = []

    # Add structured summary
    if not structured.data.empty:
        answer_parts.append("Structured Data:")
        answer_parts.append(generate_sql_answer(question, structured))

    # Add document context
    if documents.chunks:
        answer_parts.append("\n\nRelated Documents:")
        for i, chunk in enumerate(documents.chunks[:2], 1):
            answer_parts.append(f"{i}. {chunk['doc_id']}: {chunk['text'][:100]}...")

    return "\n".join(answer_parts)


# ============================================================================
# MAIN Q&A INTERFACE
# ============================================================================

def ask(question: str) -> Answer:
    """
    Main Q&A interface
    """
    print("\n" + "="*80)
    print(f"QUESTION: {question}")
    print("="*80)

    answer = generate_answer(question)

    print(f"\nANSWER:")
    print(answer.answer_text)

    if answer.provenance:
        print(f"\n\nPROVENANCE:")
        for source in answer.provenance[:5]:
            print(f"  - {source}")

    if answer.next_actions:
        print(f"\n\nSUGGESTED NEXT ACTIONS:")
        for action in answer.next_actions:
            print(f"  - {action}")

    print("\n" + "-"*80)

    return answer


# ============================================================================
# DEMO QUERIES
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*80)
    print("Natural Language Q&A System - Interactive Demo")
    print("="*80)

    demo_questions = [
        "What is the total revenue?",
        "Show me the top 5 customers by lifetime value",
        "How does revenue break down by channel?",
        "Find receipts for electronics purchases",
        "How many duplicate customers were found?",
        "Show me customer service complaints about product quality"
    ]

    print("\nDemo Questions:\n")
    for i, q in enumerate(demo_questions, 1):
        print(f"{i}. {q}")

    print("\n" + "="*80)
    print("Running Demo Queries...")
    print("="*80)

    for question in demo_questions:
        ask(question)

    print("\n\n" + "="*80)
    print("Q&A System Ready!")
    print("="*80)
    print("\nUsage: ask('your question here')")

    duck_conn.close()
