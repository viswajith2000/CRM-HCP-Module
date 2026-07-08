"""Database models for the HCP CRM module."""
from datetime import datetime, date

from sqlalchemy import String, Text, Date, DateTime, Boolean, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class HCP(Base):
    """A Healthcare Professional (doctor, pharmacist, nurse, ...)."""

    __tablename__ = "hcps"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    specialty: Mapped[str] = mapped_column(String(120), default="General Medicine")
    hospital: Mapped[str] = mapped_column(String(200), default="")
    city: Mapped[str] = mapped_column(String(100), default="")
    email: Mapped[str] = mapped_column(String(200), default="")
    phone: Mapped[str] = mapped_column(String(40), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    interactions: Mapped[list["Interaction"]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan"
    )
    follow_ups: Mapped[list["FollowUp"]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan"
    )


class Interaction(Base):
    """A logged interaction between a field rep and an HCP."""

    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id"), index=True)
    interaction_type: Mapped[str] = mapped_column(String(40), default="Meeting")
    interaction_date: Mapped[date] = mapped_column(Date, default=date.today)
    products_discussed: Mapped[str] = mapped_column(String(300), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    summary: Mapped[str] = mapped_column(Text, default="")  # AI-generated summary
    sentiment: Mapped[str] = mapped_column(String(20), default="Neutral")
    samples_provided: Mapped[str] = mapped_column(String(300), default="")
    follow_up_required: Mapped[bool] = mapped_column(Boolean, default=False)
    logged_via: Mapped[str] = mapped_column(String(20), default="form")  # form | chat
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    hcp: Mapped["HCP"] = relationship(back_populates="interactions")


class FollowUp(Base):
    """A follow-up reminder scheduled with an HCP."""

    __tablename__ = "follow_ups"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id"), index=True)
    due_date: Mapped[date] = mapped_column(Date)
    note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | done
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    hcp: Mapped["HCP"] = relationship(back_populates="follow_ups")
