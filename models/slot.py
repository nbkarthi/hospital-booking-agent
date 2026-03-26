"""Slot model — a time slot offered by a staff member at a clinic."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import AuditMixin, Base


class Slot(AuditMixin, Base):
    __tablename__ = "slots"

    clinic_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("clinics.id"), nullable=False
    )
    staff_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("staff.id"), nullable=False
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="available")

    clinic = relationship("Clinic", back_populates="slots")
    staff_member = relationship("Staff", back_populates="slots")
    appointments = relationship("Appointment", back_populates="slot")
