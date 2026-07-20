from typing import Any

from pydantic import BaseModel, model_validator


class ToolResultMeta(BaseModel):
    request_id: str
    duration_ms: float


class ToolError(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ToolResult[DataT](BaseModel):
    success: bool
    tool: str
    data: DataT | None = None
    error: ToolError | None = None
    meta: ToolResultMeta

    @model_validator(mode="after")
    def check_data_xor_error(self) -> "ToolResult[DataT]":
        if self.success:
            if self.data is None or self.error is not None:
                raise ValueError("Success result must have data and no error")
        else:
            if self.data is not None or self.error is None:
                raise ValueError("Failure result must have error and no data")
        return self
