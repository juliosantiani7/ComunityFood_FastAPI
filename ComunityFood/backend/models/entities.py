from backend.services.clock import utc_now
"""Entidades persistentes. Una cuenta tiene un rol; los permisos son por restaurante."""
from datetime import datetime
from sqlalchemy import String, Text, Integer, ForeignKey, DateTime, Boolean, Float, CheckConstraint, Index, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(160), unique=True)
    password_hash: Mapped[str] = mapped_column(String(250))
    role: Mapped[str] = mapped_column(String(12))
    __table_args__ = (CheckConstraint("role IN ('cliente','dueno','trabajador')"),)

class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(100))
    cuisine: Mapped[str] = mapped_column(String(60))
    district: Mapped[str] = mapped_column(String(60))
    address: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text)
    image: Mapped[str] = mapped_column(String(40), default="hero.png")
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class Membership(Base):
    __tablename__ = "memberships"
    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (UniqueConstraint("restaurant_id", "user_id"),)

class Invitation(Base):
    __tablename__ = "invitations"
    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    email: Mapped[str] = mapped_column(String(160))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires: Mapped[datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)

class Review(Base):
    __tablename__ = "reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    restaurant_id: Mapped[int] = mapped_column(ForeignKey("restaurants.id"))
    client_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    stars: Mapped[int] = mapped_column(Integer)
    comment: Mapped[str] = mapped_column(Text)
    created: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    edited: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    response: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    responder_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    sentiment: Mapped[str | None] = mapped_column(String(12), nullable=True)
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    sentiment_model: Mapped[str | None] = mapped_column(String(180), nullable=True)
    __table_args__ = (
        CheckConstraint("stars BETWEEN 1 AND 5"),
        CheckConstraint("length(trim(comment)) BETWEEN 1 AND 1000"),
        CheckConstraint("(response IS NULL AND response_at IS NULL) OR (response IS NOT NULL AND response_at IS NOT NULL)"),
        Index("one_pending_per_client", "restaurant_id", "client_id", unique=True,
              sqlite_where=text("response IS NULL"), postgresql_where=text("response IS NULL")),
    )
