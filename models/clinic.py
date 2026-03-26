"""Clinic model — a branch belonging to a business."""

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import AuditMixin, Base


class Clinic(AuditMixin, Base):
    __tablename__ = "clinics"

    business_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("businesses.id"), nullable=False
    )
    branch: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)

    business = relationship("Business", back_populates="clinics")
    staff = relationship("Staff", back_populates="clinic")
    customers = relationship("Customer", back_populates="clinic")
    slots = relationship("Slot", back_populates="clinic")
