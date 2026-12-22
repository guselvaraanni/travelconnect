"""Saved destination business rules."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models.saved_destination import SavedDestination
from app.services.destination_service import get_destination_or_404
from app.utils.exceptions import AppError


class SavedDestinationNotFoundError(AppError):
    def __init__(self, saved_id: int) -> None:
        super().__init__(
            code="saved_destination_not_found",
            message=f"Saved destination {saved_id} was not found.",
            status=404,
        )


class SavedDestinationConflictError(AppError):
    def __init__(self, destination_id: int) -> None:
        super().__init__(
            code="saved_destination_conflict",
            message=f"Destination {destination_id} is already saved.",
            status=409,
        )


def save_destination(destination_id: int, note: str | None = None) -> SavedDestination:
    """Save a previously resolved destination."""
    get_destination_or_404(destination_id)

    existing = db.session.scalar(
        select(SavedDestination).where(SavedDestination.destination_id == destination_id)
    )
    if existing is not None:
        raise SavedDestinationConflictError(destination_id)

    saved = SavedDestination(destination_id=destination_id, note=_clean_note(note))
    db.session.add(saved)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise SavedDestinationConflictError(destination_id) from exc

    db.session.refresh(saved)
    return _load_saved(saved.id)


def list_saved_destinations() -> list[SavedDestination]:
    statement = (
        select(SavedDestination)
        .options(joinedload(SavedDestination.destination))
        .order_by(SavedDestination.created_at.desc(), SavedDestination.id.desc())
    )
    return list(db.session.scalars(statement).unique())


def delete_saved_destination(saved_id: int) -> None:
    saved = db.session.get(SavedDestination, saved_id)
    if saved is None:
        raise SavedDestinationNotFoundError(saved_id)
    db.session.delete(saved)
    db.session.commit()


def _load_saved(saved_id: int) -> SavedDestination:
    statement = (
        select(SavedDestination)
        .options(joinedload(SavedDestination.destination))
        .where(SavedDestination.id == saved_id)
    )
    saved = db.session.scalars(statement).unique().one()
    return saved


def _clean_note(note: str | None) -> str | None:
    if note is None:
        return None
    cleaned = note.strip()
    return cleaned or None
