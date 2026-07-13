from typing import Literal

from pydantic import BaseModel


class ApplicationHealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    environment: str


class DatabaseHealthResponse(BaseModel):
    status: Literal["ok", "error"]
    database: Literal["reachable", "unreachable"]
    message: str
