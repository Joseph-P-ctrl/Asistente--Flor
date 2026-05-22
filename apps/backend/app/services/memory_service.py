from sqlalchemy.orm import Session

from app.models.memory import MemoryEntry
from app.schemas.memory import MemoryCreate


class MemoryService:
    def create(self, db: Session, payload: MemoryCreate) -> MemoryEntry:
        entry = MemoryEntry(category=payload.category, key=payload.key, value=payload.value)
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    def list(self, db: Session) -> list[MemoryEntry]:
        return db.query(MemoryEntry).order_by(MemoryEntry.id.desc()).all()


memory_service = MemoryService()
