"""Slot generator — creates slots for all staff across all clinics for the next N days.

Called on app startup and from seed.py. Only creates slots that don't already exist.
"""

import logging
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session
from ulid import ULID

from models.business import Business
from models.clinic import Clinic
from models.slot import Slot
from models.staff import Staff
from models.staff_off_day import StaffOffDay

logger = logging.getLogger(__name__)

SLOT_WINDOW_DAYS = 7


def generate_slots(db: Session, days: int = SLOT_WINDOW_DAYS) -> dict:
    """Generate slots for all active staff for the next `days` days.

    Skips any (staff_id, starts_at) that already has a slot.
    Marks slots as 'unavailable' if the staff member has a holiday on that date.
    """
    today = date.today()
    created = 0
    skipped = 0

    off_days = (
        db.query(StaffOffDay.staff_id, StaffOffDay.off_date)
        .filter(StaffOffDay.valid == True, StaffOffDay.off_date >= today)
        .all()
    )
    off_day_set = {(row.staff_id, row.off_date) for row in off_days}

    clinics = db.query(Clinic).all()
    for clinic in clinics:
        business = db.query(Business).filter(Business.id == clinic.business_id).first()
        if not business:
            continue

        dur = business.slot_duration_minutes or 15
        start_h, start_m = map(int, (business.operating_start_time or "09:00").split(":"))
        end_h, end_m = map(int, (business.operating_end_time or "21:00").split(":"))

        lunch_start_min = None
        lunch_end_min = None
        if business.lunch_break_start and business.lunch_break_end:
            lh, lm = map(int, business.lunch_break_start.split(":"))
            lunch_start_min = lh * 60 + lm
            lh2, lm2 = map(int, business.lunch_break_end.split(":"))
            lunch_end_min = lh2 * 60 + lm2

        staff_list = db.query(Staff).filter(Staff.clinic_id == clinic.id, Staff.valid == True).all()
        if not staff_list:
            continue

        future_start = datetime.combine(today, datetime.min.time())
        future_end = datetime.combine(today + timedelta(days=days), datetime.max.time())
        existing_slots = (
            db.query(Slot.staff_id, Slot.starts_at)
            .filter(
                Slot.clinic_id == clinic.id,
                Slot.starts_at >= future_start,
                Slot.starts_at <= future_end,
            )
            .all()
        )
        existing_keys = {(row.staff_id, row.starts_at) for row in existing_slots}

        possible_starts = list(range(start_h * 60 + start_m, end_h * 60 + end_m, dur))

        batch = []
        for day_offset in range(days):
            slot_date = today + timedelta(days=day_offset)
            base_dt = datetime.combine(slot_date, datetime.min.time())

            for staff_member in staff_list:
                is_off = (staff_member.id, slot_date) in off_day_set

                for start_min in possible_starts:
                    if lunch_start_min is not None and lunch_start_min <= start_min < lunch_end_min:
                        continue
                    h, m = divmod(start_min, 60)
                    starts_at = base_dt.replace(hour=h, minute=m)
                    ends_at = starts_at + timedelta(minutes=dur)

                    if (staff_member.id, starts_at) in existing_keys:
                        skipped += 1
                        continue

                    status = "unavailable" if is_off else "available"
                    batch.append(Slot(
                        id=str(ULID()),
                        clinic_id=clinic.id,
                        staff_id=staff_member.id,
                        starts_at=starts_at,
                        ends_at=ends_at,
                        status=status,
                    ))
                    created += 1

        if batch:
            db.add_all(batch)

    if created > 0:
        db.commit()

    logger.info("Slot generation complete: %d created, %d skipped", created, skipped)
    return {"created": created, "skipped": skipped}
