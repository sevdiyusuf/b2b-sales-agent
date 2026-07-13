from typing import Literal

from pydantic import BaseModel


class LivenessData(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    environment: str


class ReadinessData(BaseModel):
    status: Literal["ready", "not_ready"]
    database: Literal["reachable", "unreachable"]
    message: str
