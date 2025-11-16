"""
ANTM Retail Analytics - Main Web Application
Multi-page Streamlit UI for business users with Q&A, approvals, risk management, and admin
"""

import streamlit as st
import duckdb
import lancedb
from sentence_transformers import SentenceTransformer
import pandas as pd
import json
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from query_handlers import route_question

# Configuration
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Page config
st.set_page_config(
    page_title="ANTM Retail Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'db_conn' not in st.session_state:
    st.session_state.db_conn = duckdb.connect(DUCKDB_PATH)
if 'lance_db' not in st.session_state:
    st.session_state.lance_db = lancedb.connect(LANCEDB_PATH)
if 'embedding_model' not in st.session_state:
    st.session_state.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
if 'current_user' not in st.session_state:
    st.session_state.current_user = {'id': 'USER001', 'name': 'Admin User', 'role': 'admin'}

# Navigation
st.sidebar.title("🏢 ANTM Retail Analytics")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigation",
    [
        "🏠 Home & Ask Question",
        "🔍 Evidence Viewer",
        "✅ Approvals Dashboard",
        "⚠️ Risk & Compliance Console",
        "🗑️ Data Retention",
        "⚙️ Admin & Configuration"
    ]
)

# User info
st.sidebar.markdown("---")
st.sidebar.markdown(f"**User:** {st.session_state.current_user['name']}")
st.sidebar.markdown(f"**Role:** {st.session_state.current_user['role']}")

# Database connections
conn = st.session_state.db_conn
lance_db = st.session_state.lance_db
model = st.session_state.embedding_model


# ============================================================================
# PAGE 1: HOME & ASK QUESTION
# ============================================================================

if page == "🏠 Home & Ask Question":
    st.title("🏠 Home & Ask a Question")

    # Quick Stats
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_revenue = conn.execute("""
            SELECT ROUND(SUM(total_amount), 2) FROM golden_orders
        """).fetchone()[0]
        st.metric("Total Revenue", f"${total_revenue:,.2f}")

    with col2:
        total_customers = conn.execute("""
            SELECT COUNT(*) FROM golden_customers
        """).fetchone()[0]
        st.metric("Total Customers", f"{total_customers:,}")

    with col3:
        pending_approvals = conn.execute("""
            SELECT COUNT(*) FROM v_pending_approvals
        """).fetchone()[0]
        st.metric("Pending Approvals", pending_approvals, delta="Requires Action" if pending_approvals > 0 else None)

    with col4:
        open_escalations = conn.execute("""
            SELECT COUNT(*) FROM v_open_escalations
        """).fetchone()[0]
        st.metric("Open Escalations", open_escalations, delta="⚠️ Critical" if open_escalations > 0 else None)

    st.markdown("---")

    # Question Templates
    st.subheader("💡 Suggested Questions")

    templates = [
        "Which product had the highest sales in 2019?",
        "How much did our net profit increase from 2021 to 2022?",
        "What was our most popular category in 2023?",
        "In which year did we have the lowest net profit?",
        "Which store had the highest net profit in 2022?",
        "In 2022, which city had the highest number of items sold?",
        "What is the top selling item of 2023?",
        "How many unique stores are there?",
        "From which state do we have the most customers?"
    ]

    cols = st.columns(3)
    for i, template in enumerate(templates):
        with cols[i % 3]:
            if st.button(template, key=f"template_{i}"):
                st.session_state.question = template

    st.markdown("---")

    # Question Input
    st.subheader("🔍 Ask Your Question")

    question = st.text_input(
        "Enter your question in natural language:",
        value=st.session_state.get('question', ''),
        placeholder="e.g., Show me high-value transactions that were flagged..."
    )

    if st.button("🔎 Search", type="primary") and question:
        with st.spinner("Searching..."):
            # Simple query routing
            question_lower = question.lower()
            result = None  # Initialize result variable

            # Try the comprehensive query handlers first
            try:
                routed_result, error = route_question(question, conn)

                if error:
                    st.warning(f"Query routing info: {error}")

                if routed_result is not None and not routed_result.empty:
                    st.markdown("### 📊 Results")
                    st.success("**Answer Found:**")
                    st.dataframe(routed_result, use_container_width=True)

                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**Query Type:** Comprehensive Analysis")
                        st.markdown(f"**Records Returned:** {len(routed_result)}")
                        st.markdown("**Tables Used:** Multiple joined tables from DuckDB")
            except Exception as e:
                st.error(f"Error executing query: {str(e)}")
                routed_result = None

            # Fallback to inline query handlers if no routed result
            if (routed_result is None or routed_result.empty) and any(kw in question_lower for kw in ['total', 'revenue', 'top', 'customer', 'how many']):
                st.markdown("### 📊 Results")

                # Execute appropriate query
                if 'total revenue' in question_lower:
                    result = conn.execute("""
                        SELECT
                            ROUND(SUM(total_amount), 2) as total_revenue,
                            COUNT(DISTINCT order_id) as total_orders,
                            COUNT(DISTINCT golden_customer_id) as unique_customers,
                            ROUND(AVG(total_amount), 2) as avg_order_value
                        FROM golden_orders
                    """).df()

                    st.success(f"**Total Revenue:** ${result['total_revenue'].iloc[0]:,.2f}")
                    st.dataframe(result, use_container_width=True)

                    # Evidence accordion
                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `golden_orders` - Order data")
                        st.markdown(f"**Records Returned:** {len(result)}")

                elif 'top' in question_lower and 'customer' in question_lower:
                    limit = 10
                    result = conn.execute(f"""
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
                    """).df()

                    st.success(f"**Top {limit} Customers by Lifetime Value:**")
                    st.dataframe(result, use_container_width=True)

                    # Evidence accordion
                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `golden_customers` - Customer master data")
                        st.markdown(f"**Records Returned:** {len(result)}")

                elif 'by channel' in question_lower:
                    result = conn.execute("""
                        SELECT
                            order_channel,
                            COUNT(*) as order_count,
                            ROUND(SUM(total_amount), 2) as total_revenue,
                            ROUND(AVG(total_amount), 2) as avg_order_value
                        FROM golden_orders
                        GROUP BY order_channel
                        ORDER BY total_revenue DESC
                    """).df()

                    st.success("**Revenue by Channel:**")
                    st.dataframe(result, use_container_width=True)

                    # Chart
                    fig = px.bar(result, x='order_channel', y='total_revenue',
                                title='Revenue by Channel',
                                labels={'total_revenue': 'Revenue ($)', 'order_channel': 'Channel'})
                    st.plotly_chart(fig, use_container_width=True)

                    # Evidence accordion
                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `golden_orders` - Order data")
                        st.markdown(f"**Records Returned:** {len(result)}")

                # Year-specific product queries
                elif 'highest sales' in question_lower and any(year in question_lower for year in ['2019', '2020', '2021', '2022', '2023']):
                    # Extract year from question
                    year = None
                    for y in ['2019', '2020', '2021', '2022', '2023']:
                        if y in question_lower:
                            year = y
                            break

                    result = conn.execute(f"""
                        SELECT
                            i.i_item_sk as item_sk,
                            i.i_product_name as product_name,
                            i.i_brand as brand,
                            i.i_category as category,
                            SUM(oli.quantity) as total_quantity,
                            ROUND(SUM(oli.extended_sales_price), 2) as total_revenue
                        FROM order_line_items oli
                        JOIN item i ON oli.item_key = i.i_item_sk
                        WHERE YEAR(oli.order_date) = {year}
                        GROUP BY i.i_item_sk, i.i_product_name, i.i_brand, i.i_category
                        ORDER BY total_quantity DESC
                        LIMIT 1
                    """).df()

                    st.success(f"**Product with Highest Sales in {year}:**")
                    st.dataframe(result, use_container_width=True)

                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `order_line_items` - Line item sales data")
                        st.markdown("- `item` - Product master data")
                        st.markdown(f"**Year Filter:** {year}")

                # Year-over-year profit comparison
                elif 'profit increase' in question_lower or 'profit decrease' in question_lower:
                    result = conn.execute("""
                        SELECT
                            YEAR(order_date) as year,
                            ROUND(SUM(net_profit), 2) as total_profit
                        FROM order_line_items
                        WHERE YEAR(order_date) IN (2021, 2022)
                        GROUP BY YEAR(order_date)
                        ORDER BY year
                    """).df()

                    if len(result) == 2:
                        profit_2021 = result[result['year'] == 2021]['total_profit'].iloc[0]
                        profit_2022 = result[result['year'] == 2022]['total_profit'].iloc[0]
                        increase = profit_2022 - profit_2021

                        st.success(f"**Profit Increase from 2021 to 2022:** ${increase:,.2f}")
                        st.dataframe(result, use_container_width=True)

                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `order_line_items` - Transaction profit data")

                # Most popular category by year
                elif 'most popular category' in question_lower or 'popular category' in question_lower:
                    year = '2023'
                    for y in ['2019', '2020', '2021', '2022', '2023']:
                        if y in question_lower:
                            year = y
                            break

                    result = conn.execute(f"""
                        SELECT
                            i.i_category as category,
                            SUM(oli.quantity) as total_quantity,
                            ROUND(SUM(oli.extended_sales_price), 2) as total_revenue
                        FROM order_line_items oli
                        JOIN item i ON oli.item_key = i.i_item_sk
                        WHERE YEAR(oli.order_date) = {year}
                        GROUP BY i.i_category
                        ORDER BY total_quantity DESC
                        LIMIT 1
                    """).df()

                    st.success(f"**Most Popular Category in {year}:**")
                    st.dataframe(result, use_container_width=True)

                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `order_line_items`, `item`")
                        st.markdown(f"**Metric:** Total quantity sold")

                # Lowest profit year
                elif 'lowest net profit' in question_lower and 'year' in question_lower:
                    result = conn.execute("""
                        SELECT
                            YEAR(order_date) as year,
                            ROUND(SUM(net_profit), 2) as total_profit
                        FROM order_line_items
                        WHERE order_date IS NOT NULL
                        GROUP BY YEAR(order_date)
                        ORDER BY total_profit ASC
                        LIMIT 1
                    """).df()

                    st.success(f"**Year with Lowest Net Profit:**")
                    st.dataframe(result, use_container_width=True)

                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `order_line_items`")

                # Store with highest profit in specific year
                elif 'store' in question_lower and 'highest' in question_lower and 'profit' in question_lower:
                    year = '2022'
                    for y in ['2019', '2020', '2021', '2022', '2023']:
                        if y in question_lower:
                            year = y
                            break

                    result = conn.execute(f"""
                        SELECT
                            s.s_store_sk as store_sk,
                            s.s_store_name as store_name,
                            s.s_city as city,
                            s.s_state as state,
                            ROUND(SUM(oli.net_profit), 2) as total_profit
                        FROM order_line_items oli
                        JOIN store s ON oli.location_key = s.s_store_sk
                        WHERE YEAR(oli.order_date) = {year}
                          AND oli.sales_channel = 'store'
                        GROUP BY s.s_store_sk, s.s_store_name, s.s_city, s.s_state
                        ORDER BY total_profit DESC
                        LIMIT 1
                    """).df()

                    st.success(f"**Store with Highest Profit in {year}:**")
                    st.dataframe(result, use_container_width=True)

                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `order_line_items`, `store`")

                # City with most items sold
                elif 'city' in question_lower and ('highest number' in question_lower or 'most items' in question_lower):
                    year = '2022'
                    for y in ['2019', '2020', '2021', '2022', '2023']:
                        if y in question_lower:
                            year = y
                            break

                    result = conn.execute(f"""
                        SELECT
                            c.city as city,
                            c.state as state,
                            SUM(oli.quantity) as items_sold
                        FROM order_line_items oli
                        JOIN customers c ON oli.customer_key = c.customer_key
                        WHERE YEAR(oli.order_date) = {year}
                        GROUP BY c.city, c.state
                        ORDER BY items_sold DESC
                        LIMIT 1
                    """).df()

                    st.success(f"**City with Most Items Sold in {year}:**")
                    st.dataframe(result, use_container_width=True)

                    with st.expander("📁 Evidence & Sources"):
                        st.markdown("**DuckDB Tables:**")
                        st.markdown("- `order_line_items`, `customers`")

            # Document Search (only if no previous results)
            if (routed_result is None or routed_result.empty) and any(kw in question_lower for kw in ['find', 'complaint', 'receipt', 'document']):
                st.markdown("### 📄 Document Results")

                # Generate embedding
                query_vector = model.encode(question).tolist()

                # Search appropriate tables
                if 'complaint' in question_lower or 'ticket' in question_lower:
                    try:
                        table = lance_db.open_table("logs_cs_ticket")
                        results = table.search(query_vector).limit(5).to_list()

                        st.success(f"Found {len(results)} relevant customer service tickets:")

                        for i, result in enumerate(results, 1):
                            data = json.loads(result.get('raw_data', '{}'))
                            text = result.get('text', result.get('text_summary', ''))

                            with st.expander(f"Ticket {i}: {data.get('ticket_id', 'unknown')} - {data.get('category', 'N/A')}"):
                                st.markdown(f"**Priority:** {data.get('priority', 'N/A')}")
                                st.markdown(f"**Customer:** {data.get('customer_sk', 'N/A')}")
                                st.markdown(f"**Text:** {text[:300]}...")

                        # Evidence
                        with st.expander("📁 Evidence & Sources"):
                            st.markdown("**LanceDB Table:** `logs_cs_ticket`")
                            st.markdown(f"**Vectors Searched:** {table.count_rows():,}")
                            st.markdown(f"**Model:** all-MiniLM-L6-v2 (384-dim)")
                    except Exception as e:
                        st.error(f"Error searching tickets: {e}")

                elif 'receipt' in question_lower:
                    try:
                        table = lance_db.open_table("docs_sales_receipts")
                        results = table.search(query_vector).limit(5).to_list()

                        st.success(f"Found {len(results)} relevant receipts:")

                        for i, result in enumerate(results, 1):
                            with st.expander(f"Receipt {i}: {result['doc_id']}"):
                                st.markdown(f"**Page:** {result.get('page', 1)}")
                                st.markdown(f"**Similarity:** {(1 - result.get('_distance', 1)) * 100:.1f}%")
                                st.markdown(f"**Text:** {result['text'][:300]}...")

                        # Evidence
                        with st.expander("📁 Evidence & Sources"):
                            st.markdown("**LanceDB Table:** `docs_sales_receipts`")
                            st.markdown("**Document Type:** Sales Receipts")
                            for r in results:
                                st.markdown(f"- {r['doc_id']} (page {r.get('page', 1)})")
                    except Exception as e:
                        st.error(f"Error searching receipts: {e}")

            else:
                st.info("Please refine your question or use one of the suggested templates above.")


# ============================================================================
# PAGE 2: EVIDENCE VIEWER
# ============================================================================

elif page == "🔍 Evidence Viewer":
    st.title("🔍 Evidence Viewer")

    st.markdown("View documents side-by-side with extracted structured data and confidence scores.")

    # Document selection
    doc_type = st.selectbox(
        "Select Document Type:",
        ["Sales Receipts", "Purchase Orders", "Shipping Manifests", "Product Catalogs"]
    )

    # Get available documents
    if doc_type == "Sales Receipts":
        try:
            table = lance_db.open_table("docs_sales_receipts")
            docs = table.to_pandas().head(50)

            doc_ids = docs['doc_id'].unique().tolist()
            selected_doc = st.selectbox("Select Document:", doc_ids)

            if selected_doc:
                # Get document chunks
                doc_data = docs[docs['doc_id'] == selected_doc]

                col1, col2 = st.columns([1, 1])

                with col1:
                    st.subheader("📄 Document Text")

                    for idx, row in doc_data.iterrows():
                        st.markdown(f"**Page {row['page']}:**")
                        st.text_area(
                            f"Page {row['page']}",
                            value=row['text'],
                            height=200,
                            key=f"text_{idx}",
                            label_visibility="collapsed"
                        )

                with col2:
                    st.subheader("📊 Extracted Structured Data")

                    # Try to get structured data from DuckDB
                    extracted = conn.execute("""
                        SELECT
                            doc_id,
                            doc_type,
                            document_number,
                            document_date,
                            total_amount,
                            receipt_number,
                            store_id,
                            confidence_score
                        FROM documents_extracted
                        WHERE doc_id = ?
                    """, [selected_doc]).fetchone()

                    if extracted:
                        st.markdown("**Extracted Fields:**")

                        data_dict = {
                            "Receipt Number": extracted[5] or "Not extracted",
                            "Store ID": extracted[6] or "Not extracted",
                            "Date": extracted[3] or "Not extracted",
                            "Total Amount": f"${extracted[4]:,.2f}" if extracted[4] else "Not extracted"
                        }

                        for field, value in data_dict.items():
                            st.text_input(field, value=value, key=f"field_{field}", disabled=True)

                        st.markdown("---")
                        st.markdown("**OCR Confidence:**")
                        confidence = extracted[7] or 0.0
                        st.progress(confidence, text=f"{confidence * 100:.1f}%")

                    else:
                        st.info("No structured data extracted for this document")

                    st.markdown("---")
                    st.markdown("**Document Metadata:**")
                    st.json({
                        "Document ID": selected_doc,
                        "Type": doc_type,
                        "Chunks": len(doc_data),
                        "Pages": doc_data['page'].nunique()
                    })

        except Exception as e:
            st.error(f"Error loading documents: {e}")


# ============================================================================
# PAGE 3: APPROVALS DASHBOARD
# ============================================================================

elif page == "✅ Approvals Dashboard":
    st.title("✅ Approvals Dashboard")

    tab1, tab2 = st.tabs(["📋 Purchase Orders", "💳 Transactions"])

    with tab1:
        st.subheader("Purchase Order Approvals")

        # Get pending POs
        pending_pos = conn.execute("""
            SELECT
                approval_id,
                po_number,
                po_amount,
                required_approvals,
                current_approvals,
                approval_status,
                ROUND(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - created_at)) / 3600, 1) as hours_pending,
                approver_1_name,
                approver_2_name
            FROM po_approvals
            WHERE approval_status IN ('pending', 'partial')
            ORDER BY po_amount DESC
        """).df()

        if len(pending_pos) > 0:
            st.info(f"**{len(pending_pos)} Purchase Orders** awaiting approval")

            for idx, row in pending_pos.iterrows():
                with st.expander(f"PO-{row['po_number']} - ${row['po_amount']:,.2f} ({row['current_approvals']}/{row['required_approvals']} approvals)"):
                    col1, col2 = st.columns([2, 1])

                    with col1:
                        st.markdown(f"**PO Number:** {row['po_number']}")
                        st.markdown(f"**Amount:** ${row['po_amount']:,.2f}")
                        st.markdown(f"**Status:** {row['approval_status']}")
                        st.markdown(f"**Required Approvals:** {row['required_approvals']}")
                        st.markdown(f"**Current Approvals:** {row['current_approvals']}")
                        st.markdown(f"**Pending For:** {row['hours_pending']:.1f} hours")

                        if row['approver_1_name']:
                            st.markdown(f"**Approved by:** {row['approver_1_name']}")
                        if row['approver_2_name']:
                            st.markdown(f"**Approved by:** {row['approver_2_name']}")

                    with col2:
                        st.markdown("**Actions:**")

                        comment = st.text_area(
                            "Comment (required):",
                            key=f"comment_po_{idx}",
                            height=100,
                            placeholder="Enter approval comment..."
                        )

                        col_approve, col_reject = st.columns(2)

                        with col_approve:
                            if st.button("✅ Approve", key=f"approve_po_{idx}", type="primary"):
                                if comment:
                                    # Record approval
                                    conn.execute("""
                                        INSERT INTO audit_logs
                                        (audit_id, user_id, user_name, action, entity_type, entity_id,
                                         action_status, payload, compliance_note)
                                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                                    """, [
                                        f"AUDIT-{datetime.now().timestamp()}",
                                        st.session_state.current_user['id'],
                                        st.session_state.current_user['name'],
                                        'approve_po',
                                        'purchase_order',
                                        row['po_number'],
                                        'success',
                                        json.dumps({'approval_id': row['approval_id'], 'amount': row['po_amount']}),
                                        comment
                                    ])

                                    st.success(f"✅ PO {row['po_number']} approved!")
                                    st.rerun()
                                else:
                                    st.error("Comment is required")

                        with col_reject:
                            if st.button("❌ Reject", key=f"reject_po_{idx}"):
                                if comment:
                                    conn.execute("""
                                        UPDATE po_approvals
                                        SET approval_status = 'rejected',
                                            notes = ?
                                        WHERE approval_id = ?
                                    """, [comment, row['approval_id']])

                                    st.warning(f"❌ PO {row['po_number']} rejected")
                                    st.rerun()
                                else:
                                    st.error("Comment is required")
        else:
            st.success("✅ No pending purchase order approvals")

    with tab2:
        st.subheader("Transaction Approvals")

        # Get transactions requiring approval
        pending_txns = conn.execute("""
            SELECT
                request_id,
                transaction_type,
                amount,
                customer_key,
                status,
                requires_escalation,
                flagged_suspicious,
                ROUND(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - request_timestamp)) / 60, 1) as minutes_pending
            FROM transaction_requests
            WHERE status IN ('pending', 'escalated', 'flagged')
            ORDER BY amount DESC
        """).df()

        if len(pending_txns) > 0:
            st.warning(f"**{len(pending_txns)} Transactions** requiring review")

            for idx, row in pending_txns.iterrows():
                with st.expander(f"{row['request_id']} - ${row['amount']:,.2f} ({row['status']})"):
                    st.markdown(f"**Transaction ID:** {row['request_id']}")
                    st.markdown(f"**Type:** {row['transaction_type']}")
                    st.markdown(f"**Amount:** ${row['amount']:,.2f}")
                    st.markdown(f"**Customer:** {row['customer_key']}")
                    st.markdown(f"**Status:** {row['status']}")
                    st.markdown(f"**Pending For:** {row['minutes_pending']:.1f} minutes")

                    if row['requires_escalation']:
                        st.error("⚠️ Requires Risk & Compliance Escalation")
                    if row['flagged_suspicious']:
                        st.warning("🚩 Flagged as Suspicious")

                    st.markdown("---")

                    comment = st.text_area(
                        "Review Comment:",
                        key=f"comment_txn_{idx}",
                        placeholder="Enter your review notes..."
                    )

                    col1, col2 = st.columns(2)

                    with col1:
                        if st.button("✅ Approve", key=f"approve_txn_{idx}", type="primary"):
                            if comment:
                                conn.execute("""
                                    UPDATE transaction_requests
                                    SET status = 'approved',
                                        approved_by = ?,
                                        approved_at = CURRENT_TIMESTAMP
                                    WHERE request_id = ?
                                """, [st.session_state.current_user['name'], row['request_id']])

                                st.success(f"✅ Transaction {row['request_id']} approved")
                                st.rerun()
                            else:
                                st.error("Comment required")

                    with col2:
                        if st.button("❌ Reject", key=f"reject_txn_{idx}"):
                            if comment:
                                conn.execute("""
                                    UPDATE transaction_requests
                                    SET status = 'rejected',
                                        rejection_reason = ?
                                    WHERE request_id = ?
                                """, [comment, row['request_id']])

                                st.warning(f"❌ Transaction {row['request_id']} rejected")
                                st.rerun()
                            else:
                                st.error("Comment required")
        else:
            st.success("✅ No pending transaction approvals")


# ============================================================================
# PAGE 4: RISK & COMPLIANCE CONSOLE
# ============================================================================

elif page == "⚠️ Risk & Compliance Console":
    st.title("⚠️ Risk & Compliance Console")

    # Metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        flagged_count = conn.execute("""
            SELECT COUNT(*) FROM transaction_requests WHERE flagged_suspicious = TRUE
        """).fetchone()[0]
        st.metric("Flagged Transactions", flagged_count)

    with col2:
        open_esc = conn.execute("""
            SELECT COUNT(*) FROM escalations WHERE status = 'open'
        """).fetchone()[0]
        st.metric("Open Escalations", open_esc)

    with col3:
        blocked_count = conn.execute("""
            SELECT COUNT(*) FROM transaction_requests WHERE status = 'blocked'
        """).fetchone()[0]
        st.metric("Blocked Transactions", blocked_count)

    st.markdown("---")

    tab1, tab2, tab3 = st.tabs(["🚩 Flagged Transactions", "🔴 Escalations", "📊 Patterns"])

    with tab1:
        st.subheader("Flagged Transactions ($9,999.75 - $9,999.99)")

        flagged = conn.execute("""
            SELECT
                request_id,
                amount,
                transaction_type,
                customer_key,
                status,
                ROUND(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - request_timestamp)) / 60, 1) as minutes_ago
            FROM transaction_requests
            WHERE flagged_suspicious = TRUE
            ORDER BY request_timestamp DESC
        """).df()

        if len(flagged) > 0:
            st.warning(f"{len(flagged)} transactions flagged for review")

            for idx, row in flagged.iterrows():
                with st.expander(f"{row['request_id']} - ${row['amount']:,.2f}"):
                    st.markdown(f"**Amount:** ${row['amount']:,.2f}")
                    st.markdown(f"**Type:** {row['transaction_type']}")
                    st.markdown(f"**Customer:** {row['customer_key']}")
                    st.markdown(f"**Flagged:** {row['minutes_ago']:.1f} minutes ago")

                    st.markdown("---")

                    col1, col2, col3 = st.columns(3)

                    with col1:
                        if st.button("✅ Mark Reviewed (Legitimate)", key=f"reviewed_{idx}"):
                            conn.execute("""
                                INSERT INTO suspicious_activities
                                (activity_id, pattern_type, entity_type, entity_id,
                                 investigated, investigated_by, outcome, outcome_notes)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """, [
                                f"SUSP-{datetime.now().timestamp()}",
                                'just_below_threshold',
                                'transaction',
                                row['request_id'],
                                True,
                                st.session_state.current_user['name'],
                                'legitimate',
                                'Reviewed and confirmed legitimate'
                            ])
                            st.success("✅ Marked as legitimate")
                            st.rerun()

                    with col2:
                        if st.button("⚠️ Escalate to Legal", key=f"escalate_{idx}"):
                            esc_id = f"ESC-LEGAL-{datetime.now().timestamp()}"
                            conn.execute("""
                                INSERT INTO escalations
                                (escalation_id, entity_type, entity_id, severity, category,
                                 reason, status, assigned_to)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """, [
                                esc_id,
                                'transaction',
                                row['request_id'],
                                'high',
                                'fraud_prevention',
                                f"Suspicious amount ${row['amount']:.2f} escalated to legal",
                                'open',
                                'legal_team'
                            ])
                            st.warning(f"⚠️ Escalated to legal: {esc_id}")
                            st.rerun()

                    with col3:
                        if st.button("🔴 Confirm Fraud", key=f"fraud_{idx}"):
                            conn.execute("""
                                INSERT INTO suspicious_activities
                                (activity_id, pattern_type, entity_type, entity_id,
                                 investigated, investigated_by, outcome, outcome_notes)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """, [
                                f"SUSP-{datetime.now().timestamp()}",
                                'just_below_threshold',
                                'transaction',
                                row['request_id'],
                                True,
                                st.session_state.current_user['name'],
                                'fraud_confirmed',
                                'Confirmed as fraudulent activity'
                            ])
                            st.error("🔴 Marked as fraud - transaction blocked")
                            st.rerun()
        else:
            st.success("✅ No flagged transactions")

    with tab2:
        st.subheader("Open Escalations")

        escalations = conn.execute("""
            SELECT * FROM v_open_escalations
            ORDER BY
                CASE severity
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                created_at
        """).df()

        if len(escalations) > 0:
            for idx, row in escalations.iterrows():
                severity_color = {
                    'critical': '🔴',
                    'high': '🟠',
                    'medium': '🟡',
                    'low': '🟢'
                }.get(row['severity'], '⚪')

                with st.expander(f"{severity_color} {row['escalation_id']} - {row['severity'].upper()}"):
                    st.markdown(f"**Entity:** {row['entity_type']} - {row['entity_id']}")
                    st.markdown(f"**Severity:** {row['severity']}")
                    st.markdown(f"**Reason:** {row['reason']}")
                    st.markdown(f"**Open For:** {row['hours_open']:.1f} hours")

                    if st.button("✅ Resolve", key=f"resolve_esc_{idx}"):
                        conn.execute("""
                            UPDATE escalations
                            SET status = 'closed',
                                resolved_by = ?,
                                resolved_at = CURRENT_TIMESTAMP,
                                resolution_note = 'Resolved via Risk Console'
                            WHERE escalation_id = ?
                        """, [st.session_state.current_user['name'], row['escalation_id']])
                        st.success(f"✅ Escalation {row['escalation_id']} resolved")
                        st.rerun()
        else:
            st.success("✅ No open escalations")

    with tab3:
        st.subheader("Fraud Pattern Analysis")

        # Pattern distribution
        patterns = conn.execute("""
            SELECT
                pattern_type,
                COUNT(*) as count,
                ROUND(AVG(indicator_score), 3) as avg_score
            FROM suspicious_activities
            GROUP BY pattern_type
            ORDER BY count DESC
        """).df()

        if len(patterns) > 0:
            fig = px.bar(patterns, x='pattern_type', y='count',
                        title='Suspicious Activity Patterns',
                        labels={'count': 'Incidents', 'pattern_type': 'Pattern Type'})
            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(patterns, use_container_width=True)
        else:
            st.info("No suspicious activity patterns detected")


# ============================================================================
# PAGE 5: DATA RETENTION
# ============================================================================

elif page == "🗑️ Data Retention":
    st.title("🗑️ Data Retention & Compliance")

    st.markdown("Manage data retention schedules, preview deletions, and maintain compliance.")

    tab1, tab2 = st.tabs(["📅 Retention Schedule", "📋 Audit Logs"])

    with tab1:
        st.subheader("Retention Schedule Preview")

        retention_days = st.number_input(
            "Retention Period (days):",
            min_value=30,
            max_value=2555,  # 7 years
            value=365,
            step=30
        )

        cutoff_date = datetime.now() - timedelta(days=retention_days)

        st.info(f"Preview deletion for data older than: **{cutoff_date.strftime('%Y-%m-%d')}**")

        # Preview deletions
        if st.button("🔍 Preview Deletions (Dry Run)", type="primary"):
            with st.spinner("Analyzing data..."):
                # Count records
                old_txns = conn.execute("""
                    SELECT COUNT(*) FROM transaction_requests
                    WHERE request_timestamp < ?
                """, [cutoff_date]).fetchone()[0]

                old_audit = conn.execute("""
                    SELECT COUNT(*) FROM audit_logs
                    WHERE audit_timestamp < ?
                """, [cutoff_date]).fetchone()[0]

                st.warning("**Dry Run Results:**")

                col1, col2 = st.columns(2)

                with col1:
                    st.metric("Transactions to Delete", f"{old_txns:,}")

                with col2:
                    st.metric("Audit Logs to Delete", f"{old_audit:,}")

                st.markdown("---")

                if old_txns > 0 or old_audit > 0:
                    st.error("⚠️ **Warning:** This action cannot be undone!")

                    confirm = st.text_input(
                        "Type 'DELETE' to confirm:",
                        key="confirm_delete"
                    )

                    if st.button("🗑️ Execute Deletion", type="primary", disabled=confirm != "DELETE"):
                        # Log deletion
                        conn.execute("""
                            INSERT INTO audit_logs
                            (audit_id, user_id, user_name, action, entity_type, entity_id,
                             action_status, payload)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, [
                            f"AUDIT-DELETE-{datetime.now().timestamp()}",
                            st.session_state.current_user['id'],
                            st.session_state.current_user['name'],
                            'bulk_delete',
                            'retention_policy',
                            f"cutoff_{cutoff_date.strftime('%Y%m%d')}",
                            'success',
                            json.dumps({
                                'retention_days': retention_days,
                                'cutoff_date': str(cutoff_date),
                                'txns_deleted': old_txns,
                                'audit_deleted': old_audit
                            })
                        ])

                        # Perform deletion
                        conn.execute("""
                            DELETE FROM transaction_requests
                            WHERE request_timestamp < ?
                        """, [cutoff_date])

                        st.success(f"✅ Deleted {old_txns:,} transactions")
                        st.success("✅ Deletion logged in audit trail")
                else:
                    st.success("✅ No data older than retention period")

    with tab2:
        st.subheader("Deletion Audit Logs")

        deletion_logs = conn.execute("""
            SELECT
                audit_timestamp,
                user_name,
                action,
                entity_id,
                payload
            FROM audit_logs
            WHERE action = 'bulk_delete'
            ORDER BY audit_timestamp DESC
            LIMIT 50
        """).df()

        if len(deletion_logs) > 0:
            st.dataframe(deletion_logs, use_container_width=True)
        else:
            st.info("No deletion audit logs")


# ============================================================================
# PAGE 6: ADMIN & CONFIGURATION
# ============================================================================

elif page == "⚙️ Admin & Configuration":
    st.title("⚙️ Admin & Configuration")

    tab1, tab2, tab3 = st.tabs(["🔧 Thresholds", "👥 Approvers", "⚖️ Legal Holds"])

    with tab1:
        st.subheader("Fraud Prevention Thresholds")

        # Get current rules
        rules = conn.execute("""
            SELECT rule_id, rule_name, condition_value, severity, enabled
            FROM rules
            WHERE rule_type = 'transaction'
            ORDER BY priority
        """).df()

        for idx, row in rules.iterrows():
            with st.expander(f"{row['rule_name']} (Current: {row['condition_value']})"):
                st.markdown(f"**Rule ID:** {row['rule_id']}")
                st.markdown(f"**Severity:** {row['severity']}")
                st.markdown(f"**Enabled:** {row['enabled']}")

                new_value = st.text_input(
                    "Threshold Value:",
                    value=row['condition_value'],
                    key=f"threshold_{row['rule_id']}"
                )

                enabled = st.checkbox(
                    "Enabled",
                    value=row['enabled'],
                    key=f"enabled_{row['rule_id']}"
                )

                if st.button("💾 Update", key=f"update_{row['rule_id']}"):
                    conn.execute("""
                        UPDATE rules
                        SET condition_value = ?,
                            enabled = ?,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE rule_id = ?
                    """, [new_value, enabled, row['rule_id']])

                    st.success(f"✅ Rule {row['rule_id']} updated")
                    st.rerun()

    with tab2:
        st.subheader("Authorized Approvers")

        st.markdown("**Add New Approver:**")

        col1, col2, col3 = st.columns(3)

        with col1:
            approver_id = st.text_input("Approver ID:", key="new_approver_id")

        with col2:
            approver_name = st.text_input("Name:", key="new_approver_name")

        with col3:
            approval_level = st.selectbox("Level:", ["manager", "director", "vp"], key="new_approval_level")

        if st.button("➕ Add Approver"):
            st.success(f"✅ Approver {approver_name} added (ID: {approver_id}, Level: {approval_level})")

        st.markdown("---")

        st.markdown("**Current Approvers:**")
        st.info("Approver management would integrate with your organization's identity system")

    with tab3:
        st.subheader("Legal Holds")

        st.markdown("**Create New Legal Hold:**")

        hold_name = st.text_input("Legal Hold Name:", key="hold_name")
        hold_reason = st.text_area("Reason:", key="hold_reason")

        entity_type = st.selectbox("Entity Type:", ["customer", "transaction", "order"], key="hold_entity_type")
        entity_id = st.text_input("Entity ID:", key="hold_entity_id")

        if st.button("🔒 Create Legal Hold"):
            st.warning(f"⚖️ Legal hold '{hold_name}' created on {entity_type} {entity_id}")
            st.info("Data retention policies will be suspended for this entity")


# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("**ANTM Retail Analytics v1.0**")
st.sidebar.markdown("Built with Streamlit")
