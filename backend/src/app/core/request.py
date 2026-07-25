from starlette.requests import Request

UNKNOWN_REQUEST_ID = "unknown"


def get_request_id(request: Request) -> str:
    """Return the request ID assigned by middleware."""

    return getattr(request.state, "request_id", UNKNOWN_REQUEST_ID)
