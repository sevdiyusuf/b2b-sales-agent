Python Standards
Use Python 3.12 typing syntax.
Use strict and explicit type annotations.
Use Pydantic v2 APIs.
Use SQLAlchemy 2.x Mapped and mapped_column.
Use Alembic for persistent schema changes.
Do not call Base.metadata.create_all() during application startup.
Database, network, file and external-service I/O must use async APIs.
Pure transformations, validators, factories and mapping helpers may remain synchronous.
Avoid mutable default arguments.
Prefer constructor injection for services and tools.
Do not create global mutable registries or service singletons.
Use UUID identifiers and timezone-aware timestamps according to existing project conventions.
Preserve the existing data/meta success response and error/meta error response structures.
Error Handling
Domain and application failures must use controlled application exceptions.
Persistence-specific errors must be translated at an appropriate application or infrastructure boundary.
Do not expose database URLs, credentials, tracebacks or internal exception details to users.
Do not swallow exceptions with broad empty try/except blocks.
Boundary layers may catch expected exceptions to translate, log or return a controlled result.
Unexpected exceptions must remain visible in internal logs.
Change Discipline
Make the smallest change that fully satisfies the current task.
Do not perform unrelated refactors.
Do not add dependencies, migrations, endpoints or public APIs unless the current task explicitly requires them.
Do not modify tests merely to make broken production code pass.
Do not weaken type safety to silence an error.