from dataclasses import dataclass

from app.core.context import RequestContext


@dataclass(frozen=True, slots=True)
class EmbeddingContext(RequestContext):
    pass
