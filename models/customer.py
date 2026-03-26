"""Customer model — a customer belonging to a clinic."""

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import AuditMixin, Base


class Customer(AuditMixin, Base):
    __tablename__ = "customers"

    clinic_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("clinics.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    address: Mapped[str | None] = mapped_column(String, nullable=True)

    clinic = relationship("Clinic", back_populates="customers")
    appointments = relationship("Appointment", back_populates="customer")
