"""Shared Flask extensions.

Created here once, then initialised inside create_app(). Keeping them
outside the factory avoids circular imports between models and the app.
"""

from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """SQLAlchemy 2.x declarative base used by Flask-SQLAlchemy."""


db = SQLAlchemy(model_class=Base)
migrate = Migrate()
