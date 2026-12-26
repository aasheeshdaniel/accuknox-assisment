# Problem Statement 1 — Tasks 4 & 5 (Complex Code Links)

## 4. Most Complex Python Code
- **Project:** RAG Hallucination Detector
- **GitHub Link:** https://github.com/aasheeshdaniel/rag--detection
- **What makes it non-trivial:** End-to-end Retrieval-Augmented Generation (RAG) hallucination detection pipeline built in Python. Processes 10K+ document chunks with Transformer embeddings, grounds answers using FLAN-T5, and trains an XGBoost classifier to detect supported vs. hallucinated LLM outputs with 90%+ accuracy.

## 5. Most Complex Database Code
- **Project:** Large-Scale E-Commerce Backend (`schema.sql` & transactional SQL queries)
- **GitHub Link:** https://github.com/aasheeshdaniel/e-commerce-largescale (see `schema.sql` and checkout/order query logic)
- **What makes it non-trivial:** Relational SQL schema (`schema.sql`) and production-style queries designed for Cloudflare D1/SQLite covering normalized tables for users, products, carts, and orders, multi-table SQL `JOIN`s for order retrieval, and atomic batch checkout operations handling GST calculation, stock updates, and idempotency keys to prevent duplicate orders and inventory race conditions.
