# Praxis924 System Architecture

This document describes the high-level system components, networking layout, and request flow for the Praxis924 production-grade platform.

---

## 1. High-Level Component Layout

The system follows a three-tier architecture contained on a single Ubuntu EC2 host. Communication between internal services is completely isolated inside a private Docker bridge network, exposed to the external world only via Nginx.

```text
               +----------------------------------------------------+
               |                Public Internet                     |
               +----------------------------------------------------+
                                      |
                                      | Ports 80 / 443 (HTTP/HTTPS)
                                      v
               +----------------------------------------------------+
               |               Nginx Reverse Proxy                  |
               |       (SSL, Rate Limits, Secure Headers)           |
               +----------------------------------------------------+
                         |                              |
      Route: "/"         |                              | Route: "/api/*"
      (Next.js Port 3000)|                              | (FastAPI Port 8000)
                         v                              v
+--------------------------------------------------------------------+
|                     Docker Private Network                         |
|                                                                    |
|   +------------------------+           +-----------------------+   |
|   | praxis924_frontend_app |           | praxis924_backend_app |   |
|   |     (Next.js App)      |           |   (FastAPI Server)    |   |
|   +------------------------+           +-----------+-----------+   |
|                                                     |              |
|                                 +------------------+-----------+   |
|                                 |                              |   |
|                                 v                              v   |
|                    +---------------------+    +------------------+ |
|                    | praxis924_redis_app |    | praxis924_db_app | |
|                    |   (Cache/Session)   |    |   (PostgreSQL)   | |
|                    +---------------------+    +------------------+ |
+--------------------------------------------------------------------+
```

---

## 2. Component Reference

### A. Host Level Nginx
- **Function**: Acts as the single entry point. Handles SSL termination (using Let's Encrypt certificates), redirects non-HTTPS traffic to HTTPS, filters requests using secure HTTP headers, and restricts aggressive crawling or script attacks via rate-limiting filters.
- **Port Binding**: Binds to host system network interfaces on ports `80` and `443`.

### B. Next.js Frontend (`praxis924_frontend_app`)
- **Function**: Serves the user interface, renders client states, integrates the Monaco editor, and connects users to learning roadmaps.
- **Access**: Restricted. Internal port `3000` is mapped only to host loopback interface (`127.0.0.1:3000`).

### C. FastAPI Backend (`praxis924_backend_app`)
- **Function**: Handles authentication endpoints, admin analytics pipelines, AI generation through the multi-provider `llm_service` chain (OpenAI → OpenRouter → Groq → NVIDIA → Gemini → Hugging Face), and database transactions.
- **Access**: Mapped to host loopback interface (`127.0.0.1:8000`).

### D. PostgreSQL Database (`praxis924_db_app`)
- **Function**: Persists user profiles, lesson records, progress metrics, and vector embeddings (using `pgvector` extension).
- **Access**: Binds to `127.0.0.1:5432`. Not reachable externally.

### E. Redis (`praxis924_redis_app`)
- **Function**: Short-lived state only: the LLM response cache, the pub/sub backplane that carries
  direct-messaging events to every backend worker, login/sign-up throttle counters, and Lucy's daily
  usage counters. Nothing in it is a system of record, and every use fails open if Redis is down.
  Details: [database-design.md](database-design.md). (Sessions are JWTs, not Redis.)
- **Access**: Binds to `127.0.0.1:6379`. Not reachable externally.

---

## 3. Data Flow & Security Boundaries

1. **Security Isolation**: Port 5432 (Postgres) and Port 6379 (Redis) do not bind to the public interface. They are unreachable from external sources even if someone attempts port-scanning.
2. **Rate Limiting Guard**: All routes under `/api/` are rate-limited to 20 requests/sec with a burst rate of 30, mitigating DDoS risks.
3. **Database Security**: Backup snapshots are stored locally under `backups/` and pruned automatically after 7 days, maintaining a clean storage size footprint.
