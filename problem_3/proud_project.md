# Problem Statement — Assignment 3

## Project Link
- **PayTapp — Security-Hardened Digital Wallet & Payment Backend:** https://github.com/aasheeshdaniel/wallet-backend-new

## 3 Lines on Why It's Hard
1. Preventing race conditions, double-spends, and negative balances during concurrent wallet transfers requires strict PostgreSQL ACID transactions, double-entry ledger logic, and idempotency safeguards so zero financial data is lost under parallel load.
2. Keeping balance lookups fast without serving stale financial state required pairing PostgreSQL with a Redis caching layer (cutting database read load by ~80% and latency from ~180ms to sub-15ms) while keeping cache invalidation consistent on every transfer.
3. Hardening financial endpoints against credential stuffing, wallet spoofing, and drain attacks required layering short-lived JWT authentication, Bcrypt hashing, strict edge payload validation, and tiered rate limiting across sensitive routes.
