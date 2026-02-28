import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ai_orc.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from ai_orc.models.department import Department
    from ai_orc.models.task import Task


class OrgStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    strategy: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    policies: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)
    status: Mapped[OrgStatus] = mapped_column(
        Enum(OrgStatus), nullable=False, default=OrgStatus.ACTIVE
    )
    config: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=dict)

    departments: Mapped[list["Department"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Organization(id={self.id}, name='{self.name}', status={self.status})>"
