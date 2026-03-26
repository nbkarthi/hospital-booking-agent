"""Appointment model — a booking linking a customer to a slot."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import AuditMixin, Base


class Appointment(AuditMixin, Base):
    __tablename__ = "appointments"

    slot_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("slots.id"), nullable=False
    )
    customer_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("customers.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    missed_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    no_show_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    rebooked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    slot = relationship("Slot", back_populates="appointments")
    customer = relationship("Customer", back_populates="appointments")
