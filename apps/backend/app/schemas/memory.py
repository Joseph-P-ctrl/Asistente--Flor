from datetime import datetime

from pydantic import BaseModel


class MemoryCreate(BaseModel):
    category: str = "general"
    key: str
    value: str


class MemoryRead(BaseModel):
    id: int
    category: str
    key: str
    value: str
    created_at: datetime

    model_config = {"from_attributes": True}
