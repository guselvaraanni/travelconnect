"""User-saved destinations."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.destination import utc_now


class SavedDestination(db.Model):
    """A destination the local app has bookmarked."""

    __tablename__ = "saved_destinations"
    __table_args__ = (
        UniqueConstraint("destination_id", name="uq_saved_destinations_destination_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    destination_id: Mapped[int] = mapped_column(
        ForeignKey("destinations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    destination = relationship("Destination", back_populates="saved_destination")
