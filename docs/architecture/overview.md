# System Architecture

## Product

B2B Technical Sales Operations Agent

## Architecture Style

Modular monolith with layered architecture.

## Core Components

- Next.js frontend
- FastAPI backend
- LangGraph agent layer
- PostgreSQL
- pgvector
- Redis
- n8n
- Docker Compose

## Main Flow

1. An inbound email is received.
2. n8n sends the email data to FastAPI.
3. The application layer creates a sales request.
4. LangGraph analyzes technical requirements.
5. RAG searches product catalogs.
6. The agent selects products and alternatives.
7. A quote draft is generated.
8. A human approves or rejects the result.

## Architectural Rules

- API endpoints do not contain business logic.
- Agent nodes do not access the database directly.
- Database access is performed through repositories.
- External systems are accessed through tools or infrastructure adapters.
- Human approval is mandatory before sending a quote.
