Project Architecture

This project is a modular monolith for a B2B Technical Sales Operations Agent.

Main stack
Python 3.12
FastAPI
Pydantic v2
SQLAlchemy 2.x async ORM
PostgreSQL
pgvector
Redis
Alembic
Next.js
LangGraph in a later sprint
Layer responsibilities
api: HTTP transport, dependency injection, request validation and DTO conversion
domain: entities, value objects, domain rules and invariants
application: use-case coordination and application services
repositories: abstract persistence contracts
infrastructure: SQLAlchemy repositories, database, cache and external adapters
tools: typed operations that call application services
agents: LangGraph state, nodes and graphs
rag: loaders, parsers, chunkers, embeddings and retrieval
models: SQLAlchemy ORM models
schemas: Pydantic API schemas
Dependency direction

Allowed flow:

API → Application Service → Unit of Work → Repository Interface → Infrastructure Implementation

Agent → Tool → Application Service

Forbidden dependencies:

API endpoints must not execute SQL.
API endpoints must not contain business rules.
Domain must not import FastAPI, SQLAlchemy, OpenAI or LangGraph.
Tools must not import FastAPI, SQLAlchemy, AsyncSession, OpenAI, LangChain or LangGraph.
Tools must not call repository implementations directly.
Repositories must not call application services or tools.
LLM and agent layers must not access PostgreSQL directly.
Tool rule

AI calls tools. Tools never call AI.

Tool responsibilities:

validate typed input,
invoke an application service,
convert output to a typed tool result,
map controlled errors,
record execution metadata.

Tool logic must not duplicate application business logic.