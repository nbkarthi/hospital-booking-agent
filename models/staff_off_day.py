"""StaffOffDay model — a day off / holiday for a staff member."""

from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import AuditMixin, Base


class StaffOffDay(AuditMixin, Base):
    __tablename__ = "staff_off_days"

    staff_id: Mapped[str] = mapped_column(
        String(26), ForeignKey("staff.id"), nullable=False
    )
    off_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str | None] = mapped_column(String, nullable=True)

    staff = relationship("Staff", back_populates="off_days")
