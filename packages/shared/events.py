from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class SensorEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    version: Literal[1] = 1
    event_id: str = Field(min_length=1, max_length=100)
    sensor_id: str = Field(pattern=r"^S\d{3}$")
    timestamp: int = Field(ge=0)
    volume: float = Field(ge=0, le=10000)
    speed: float = Field(ge=0, le=200)
    pm25: float = Field(ge=0, le=1000)
    synthetic: bool = False
