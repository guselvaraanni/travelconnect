"""Database models.

Importing this package registers every table with SQLAlchemy metadata,
which Flask-Migrate and db.create_all() both need.
"""

from app.models.destination import Destination
from app.models.external_cache import ExternalCache
from app.models.saved_destination import SavedDestination
from app.models.search_history import SearchHistory

__all__ = ["Destination", "ExternalCache", "SavedDestination", "SearchHistory"]
