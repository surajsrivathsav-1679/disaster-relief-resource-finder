"""Database schema and ORM model for the Disaster Relief Resource Finder."""

from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

RESOURCE_TYPES = ("Food", "Water", "Shelter", "Medical")
RESOURCE_STATUSES = ("Available", "Low Stock", "Out of Stock")


def utcnow() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Resource(db.Model):
    """Represents a crowdsourced emergency relief supply or service point."""

    __tablename__ = "resources"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    type = db.Column(db.String(30), nullable=False, index=True)
    location = db.Column(db.String(200), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    contact_info = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Available", index=True)
    verifications = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )

    def __init__(self, **kwargs):
        kwargs.setdefault("status", "Available")
        kwargs.setdefault("verifications", 0)
        super().__init__(**kwargs)

    def __repr__(self) -> str:
        return f"<Resource id={self.id} name={self.name!r} type={self.type!r} status={self.status!r}>"

    def to_dict(self) -> dict:
        """Serialize this resource for JSON responses."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "location": self.location,
            "description": self.description,
            "contact_info": self.contact_info,
            "status": self.status,
            "verifications": self.verifications,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
