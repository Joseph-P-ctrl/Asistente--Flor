from typing import Protocol


class Plugin(Protocol):
    name: str

    def execute(self, payload: dict) -> dict:
        ...
