from dataclasses import dataclass

from app.core.context import RequestContext


@dataclass(frozen=True, slots=True)
class ToolContext(RequestContext):
    pass
