# ADR-0001: Use a Modular Monolith

## Status

Accepted

## Context

The project is being developed as an early-stage product without an established customer base
or a large engineering team.

## Decision

The backend will be implemented as a modular monolith.

The application will run as one deployable backend while maintaining clear internal module
boundaries.

## Consequences

### Positive

- Simpler local development
- Simpler deployment
- Easier debugging
- Lower infrastructure overhead
- Modules can be extracted later if required

### Negative

- Internal boundaries must be enforced through code organization
- A poorly structured monolith could become tightly coupled

## Rejected Alternative

Microservices were rejected because they would introduce unnecessary deployment, networking,
monitoring, and operational complexity at this stage.
