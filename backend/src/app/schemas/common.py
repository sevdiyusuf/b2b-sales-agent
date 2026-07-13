from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

DataT = TypeVar("DataT")


class ResponseMeta(BaseModel):
    request_id: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ApiResponse(BaseModel, Generic[DataT]):
    data: DataT
    meta: ResponseMeta


class ApiErrorResponse(BaseModel):
    error: ErrorDetail
    meta: ResponseMeta


class MessageResponse(BaseModel):
    message: str = Field(min_length=1)
