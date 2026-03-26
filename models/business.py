"""Business model — top-level entity."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import AuditMixin, Base


class Business(AuditMixin, Base):
    __tablename__ = "businesses"

    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False)
    phone: Mapped[str] = mapped_column(String, nullable=False)
    country: Mapped[str] = mapped_column(String, nullable=False)
    address: Mapped[str] = mapped_column(String, nullable=False)
    timezone: Mapped[str] = mapped_column(String, nullable=False)
    industry: Mapped[str | None] = mapped_column(String, nullable=True)
    slot_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    operating_start_time: Mapped[str] = mapped_column(String(5), nullable=False, default="09:00")
    operating_end_time: Mapped[str] = mapped_column(String(5), nullable=False, default="21:00")
    lunch_break_start: Mapped[str | None] = mapped_column(String(5), nullable=True, default="12:30")
    lunch_break_end: Mapped[str | None] = mapped_column(String(5), nullable=True, default="14:00")

    clinics = relationship("Clinic", back_populates="business")
