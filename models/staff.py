"""Staff model — a staff member belonging to a clinic."""

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import AuditMixin, Base


class Staff(AuditMixin, Base):
    __tablename__ = "staff"

    clinic_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("clinics.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str | None] = mapped_column(String, nullable=True)

    clinic = relationship("Clinic", back_populates="staff")
    slots = relationship("Slot", back_populates="staff_member")
    off_days = relationship("StaffOffDay", back_populates="staff")
