"""Seed script — populates ClearVision Eye Clinic demo data."""

from datetime import UTC, datetime, timedelta

from ulid import ULID

from database import SessionLocal, engine
from models import Base
from models.business import Business
from models.clinic import Clinic
from models.customer import Customer
from models.staff import Staff
from models.staff_off_day import StaffOffDay
from slot_generator import generate_slots


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Idempotent — skip if data exists
    if db.query(Business).first():
        print("Data already exists. Skipping seed.")
        db.close()
        return

    now = datetime.now(UTC)

    # 1. Business
    biz = Business(
        id=str(ULID()),
        name="ClearVision Eye Clinic",
        email="info@clearvision.com",
        phone="+60312345678",
        country="Malaysia",
        address="88 Jalan Ophthalmology, Kuala Lumpur 50450",
        timezone="Asia/Kuala_Lumpur",
        industry="ophthalmology",
        slot_duration_minutes=15,
        operating_start_time="09:00",
        operating_end_time="21:00",
        lunch_break_start="12:30",
        lunch_break_end="14:00",
    )
    db.add(biz)
    db.flush()

    # 2. Clinic
    clinic = Clinic(
        id=str(ULID()),
        business_id=biz.id,
        branch="Main Branch",
        email="main@clearvision.com",
        phone="+60312345679",
    )
    db.add(clinic)
    db.flush()

    # 3. Staff — 3 eye doctors
    doctors = [
        ("Dr. Sarah Tan", "sarah.tan@clearvision.com"),
        ("Dr. Amir Hassan", "amir.hassan@clearvision.com"),
        ("Dr. Priya Nair", "priya.nair@clearvision.com"),
    ]
    staff_objects = []
    for name, email in doctors:
        s = Staff(id=str(ULID()), clinic_id=clinic.id, name=name, email=email)
        staff_objects.append(s)
    db.add_all(staff_objects)
    db.flush()

    # 4. Customers — 5 sample patients
    patients = [
        ("Ahmad Faizal", "+60123456001", "ahmad.faizal@gmail.com"),
        ("Mei Ling Chong", "+60123456002", "meiling.chong@gmail.com"),
        ("Rajesh Kumar", "+60123456003", "rajesh.kumar@gmail.com"),
        ("Siti Nurhaliza", "+60123456004", "siti.nurhaliza@gmail.com"),
        ("David Wong", "+60123456005", "david.wong@gmail.com"),
    ]
    for name, phone, email in patients:
        c = Customer(
            id=str(ULID()),
            clinic_id=clinic.id,
            name=name,
            email=email,
            phone=phone,
            address="Kuala Lumpur, Malaysia",
        )
        db.add(c)
    db.flush()

    # 5. Staff off days
    off1 = StaffOffDay(
        id=str(ULID()),
        staff_id=staff_objects[0].id,
        off_date=(now + timedelta(days=2)).date(),
        reason="Annual Leave",
    )
    off2 = StaffOffDay(
        id=str(ULID()),
        staff_id=staff_objects[1].id,
        off_date=(now + timedelta(days=5)).date(),
        reason="Conference",
    )
    db.add_all([off1, off2])
    db.flush()

    # 6. Generate slots
    result = generate_slots(db, days=7)
    print(f"  Slots: {result['created']} created, {result['skipped']} skipped")

    db.commit()

    # Summary
    print("Seed complete!")
    print(f"  Business: {biz.name}")
    print(f"  Clinic: {clinic.branch}")
    print(f"  Doctors: {len(doctors)}")
    print(f"  Patients: {len(patients)}")
    print(f"  Staff off days: 2")

    db.close()


if __name__ == "__main__":
    seed()
