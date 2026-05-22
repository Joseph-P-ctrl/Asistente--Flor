from pydantic import BaseModel


class CommandRequest(BaseModel):
    command: str


class CommandResult(BaseModel):
    accepted: bool
    detail: str
