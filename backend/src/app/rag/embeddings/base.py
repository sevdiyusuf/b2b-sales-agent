from abc import ABC, abstractmethod

from .context import EmbeddingContext
from .models import EmbeddingRequest, EmbeddingResponse


class BaseEmbeddingProvider(ABC):
    @property
    @abstractmethod
    def provider_name(self) -> str:
        ...

    @abstractmethod
    async def embed(
        self,
        *,
        request: EmbeddingRequest,
        context: EmbeddingContext,
    ) -> EmbeddingResponse:
        ...
