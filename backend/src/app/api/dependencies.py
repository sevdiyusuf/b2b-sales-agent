from fastapi import Request


def get_request_id(request: Request) -> str:
    """Return the request ID assigned by middleware."""

    return getattr(request.state, "request_id", "unknown")
