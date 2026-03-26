"""Nemo tools — booking, lookup, and OTP tools for the chat agent."""

import logging
from datetime import datetime

from sqlalchemy.orm import Session
from strands import tool
from ulid import ULID

from models.appointment import Appointment
from models.business import Business
from models.clinic import Clinic
from models.customer import Customer
from models.slot import Slot
from models.staff import Staff

logger = logging.getLogger(__name__)


def _get_db(tool_context) -> Session:
    return tool_context.invocation_state["db"]


def _get_nemo_session(tool_context) -> dict | None:
    return tool_context.invocation_state.get("nemo_session")


def _update_visitor(tool_context, **kwargs) -> None:
    session = _get_nemo_session(tool_context)
    if session:
        for key, value in kwargs.items():
            if key in session["visitor"]:
                session["visitor"][key] = value


@tool(context=True)
def nemo_lookup_customer(tool_context, phone: str) -> dict:
    """Look up a customer by phone number. Returns customer dict or {found: false}."""
    logger.info("nemo_lookup_customer(phone=%s)", phone)
    db = _get_db(tool_context)

    customer = db.query(Customer).filter(Customer.phone == phone, Customer.valid == True).first()
    if not customer and not phone.startswith("+"):
        customer = db.query(Customer).filter(
            Customer.phone.like(f"%{phone[-8:]}"),
            Customer.valid == True,
        ).first()

    if not customer:
        return {"found": False}

    _update_visitor(tool_context, name=customer.name, phone=customer.phone, customer_id=customer.id)

    return {
        "found": True,
        "customer_id": customer.id,
        "name": customer.name,
        "phone": customer.phone,
        "clinic_id": customer.clinic_id,
    }


@tool(context=True)
def nemo_create_customer(tool_context, name: str, phone: str) -> dict:
    """Create a new customer record. Assigns to the first available clinic."""
    logger.info("nemo_create_customer(name=%s, phone=%s)", name, phone)
    db = _get_db(tool_context)
    clinic = db.query(Clinic).filter(Clinic.valid == True).first()
    if not clinic:
        return {"error": "No clinic available"}

    customer = Customer(
        id=str(ULID()),
        clinic_id=clinic.id,
        name=name,
        phone=phone,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)

    _update_visitor(tool_context, name=customer.name, phone=customer.phone, customer_id=customer.id)

    return {
        "customer_id": customer.id,
        "name": customer.name,
        "phone": customer.phone,
        "clinic_id": customer.clinic_id,
    }


@tool(context=True)
def nemo_get_clinic_info(tool_context, clinic_id: str = "") -> dict:
    """Fetch clinic info: branch, address, phone, hours, doctors, services."""
    logger.info("nemo_get_clinic_info(clinic_id=%s)", clinic_id)
    db = _get_db(tool_context)

    if clinic_id:
        clinic = db.query(Clinic).filter(Clinic.id == clinic_id, Clinic.valid == True).first()
    else:
        clinic = db.query(Clinic).filter(Clinic.valid == True).first()

    if not clinic:
        return {"error": "No clinic found"}

    business = db.query(Business).filter(Business.id == clinic.business_id).first()
    staff_list = db.query(Staff).filter(Staff.clinic_id == clinic.id, Staff.valid == True).all()

    return {
        "clinic_id": clinic.id,
        "branch": clinic.branch,
        "phone": clinic.phone,
        "email": clinic.email,
        "business_name": business.name if business else None,
        "address": business.address if business else None,
        "operating_start_time": business.operating_start_time if business else "09:00",
        "operating_end_time": business.operating_end_time if business else "21:00",
        "lunch_break_start": business.lunch_break_start if business else "12:30",
        "lunch_break_end": business.lunch_break_end if business else "14:00",
        "slot_duration_minutes": business.slot_duration_minutes if business else 15,
        "doctors": [{"staff_id": s.id, "name": s.name} for s in staff_list],
    }


@tool(context=True)
def nemo_get_available_slots(
    tool_context, date: str, clinic_id: str = "", staff_id: str = "",
    preferred_time: str = "",
) -> list:
    """Fetch available slots for a given date. Returns up to 10 slots sorted by time.

    Args:
        date: Date in YYYY-MM-DD format.
        clinic_id: Optional clinic ID filter.
        staff_id: Optional staff/doctor ID filter.
        preferred_time: Optional preferred time in HH:MM format.
    """
    logger.info(
        "nemo_get_available_slots(date=%s, clinic_id=%s, staff_id=%s, preferred_time=%s)",
        date, clinic_id, staff_id, preferred_time,
    )
    db = _get_db(tool_context)

    try:
        target_date = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        return [{"error": f"Invalid date format: {date}. Use YYYY-MM-DD."}]

    day_start = datetime.combine(target_date, datetime.min.time())
    day_end = datetime.combine(target_date, datetime.max.time())

    q = db.query(Slot).filter(
        Slot.starts_at >= day_start,
        Slot.starts_at <= day_end,
        Slot.status == "available",
        Slot.valid == True,
    )

    if clinic_id:
        q = q.filter(Slot.clinic_id == clinic_id)
    else:
        first_clinic = db.query(Clinic).filter(Clinic.valid == True).first()
        if first_clinic:
            q = q.filter(Slot.clinic_id == first_clinic.id)

    if staff_id:
        q = q.filter(Slot.staff_id == staff_id)

    now = datetime.now()
    if target_date == now.date():
        q = q.filter(Slot.starts_at > now)

    if preferred_time:
        try:
            pref = datetime.strptime(preferred_time, "%H:%M").time()
            from datetime import timedelta
            pref_dt = datetime.combine(target_date, pref)
            # Show slots starting from 30 min before preferred time onward
            window_start = pref_dt - timedelta(minutes=30)
            q = q.filter(Slot.starts_at >= window_start)
        except ValueError:
            pass

    slots = q.order_by(Slot.starts_at).limit(10).all()

    result = []
    for s in slots:
        staff = db.query(Staff).filter(Staff.id == s.staff_id).first()
        result.append({
            "slot_id": s.id,
            "time": s.starts_at.strftime("%H:%M"),
            "date": s.starts_at.strftime("%Y-%m-%d"),
            "staff_id": s.staff_id,
            "staff_name": staff.name if staff else "Unknown",
        })
    return result


@tool(context=True)
def nemo_get_appointments(tool_context, customer_id: str) -> list:
    """Fetch upcoming appointments for a customer."""
    logger.info("nemo_get_appointments(customer_id=%s)", customer_id)
    db = _get_db(tool_context)

    now = datetime.now()
    appointments = (
        db.query(Appointment)
        .join(Slot, Appointment.slot_id == Slot.id)
        .filter(
            Appointment.customer_id == customer_id,
            Appointment.status.in_(["pending", "confirmed"]),
            Appointment.valid == True,
            Slot.starts_at >= now,
        )
        .order_by(Slot.starts_at)
        .all()
    )

    result = []
    for appt in appointments:
        slot = db.query(Slot).filter(Slot.id == appt.slot_id).first()
        staff = db.query(Staff).filter(Staff.id == slot.staff_id).first() if slot else None
        result.append({
            "appointment_id": appt.id,
            "status": appt.status,
            "date": slot.starts_at.strftime("%Y-%m-%d") if slot else None,
            "time": slot.starts_at.strftime("%H:%M") if slot else None,
            "staff_name": staff.name if staff else "Unknown",
            "staff_id": slot.staff_id if slot else None,
        })
    return result


@tool(context=True)
def nemo_book_slot(tool_context, slot_id: str, customer_id: str) -> dict:
    """Book a slot for the customer."""
    logger.info("nemo_book_slot(slot_id=%s, customer_id=%s)", slot_id, customer_id)
    db = _get_db(tool_context)

    slot = db.query(Slot).filter(Slot.id == slot_id).first()
    if not slot:
        return {"error": "Slot not found"}
    if slot.status != "available":
        return {"error": "Slot is no longer available"}

    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return {"error": "Customer not found"}

    appointment = Appointment(
        id=str(ULID()),
        slot_id=slot_id,
        customer_id=customer_id,
        status="confirmed",
    )
    slot.status = "booked"
    db.add(appointment)
    db.commit()
    db.refresh(appointment)

    staff = db.query(Staff).filter(Staff.id == slot.staff_id).first()
    return {
        "appointment_id": appointment.id,
        "status": "confirmed",
        "date": slot.starts_at.strftime("%Y-%m-%d"),
        "time": slot.starts_at.strftime("%H:%M"),
        "staff_name": staff.name if staff else "Unknown",
    }


@tool(context=True)
def nemo_reschedule(tool_context, appointment_id: str, new_slot_id: str) -> dict:
    """Reschedule an existing appointment to a new slot."""
    logger.info("nemo_reschedule(appointment_id=%s, new_slot_id=%s)", appointment_id, new_slot_id)
    db = _get_db(tool_context)

    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        return {"error": "Appointment not found"}

    new_slot = db.query(Slot).filter(Slot.id == new_slot_id).first()
    if not new_slot:
        return {"error": "New slot not found"}
    if new_slot.status != "available":
        return {"error": "New slot is no longer available"}

    old_slot = db.query(Slot).filter(Slot.id == appt.slot_id).first()
    if old_slot:
        old_slot.status = "available"

    appt.status = "rebooked"
    appt.rebooked_at = datetime.utcnow()

    new_appt = Appointment(
        id=str(ULID()),
        slot_id=new_slot_id,
        customer_id=appt.customer_id,
        status="confirmed",
    )
    new_slot.status = "booked"
    db.add(new_appt)
    db.commit()
    db.refresh(new_appt)

    staff = db.query(Staff).filter(Staff.id == new_slot.staff_id).first()
    return {
        "appointment_id": new_appt.id,
        "status": "confirmed",
        "date": new_slot.starts_at.strftime("%Y-%m-%d"),
        "time": new_slot.starts_at.strftime("%H:%M"),
        "staff_name": staff.name if staff else "Unknown",
    }


@tool(context=True)
def nemo_cancel(tool_context, appointment_id: str) -> dict:
    """Cancel an appointment and free the slot."""
    logger.info("nemo_cancel(appointment_id=%s)", appointment_id)
    db = _get_db(tool_context)

    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        return {"error": "Appointment not found"}

    slot = db.query(Slot).filter(Slot.id == appt.slot_id).first()
    if slot:
        slot.status = "available"

    appt.status = "cancelled"
    db.commit()
    return {"success": True, "appointment_id": appointment_id}


@tool
def nemo_send_otp(phone: str) -> dict:
    """Simulate sending a 4-digit OTP to the visitor's phone number."""
    logger.info("nemo_send_otp(phone=%s) — OTP sent (simulated)", phone)
    return {"sent": True, "message": f"OTP sent to {phone}"}


@tool
def nemo_verify_otp(phone: str, otp: str) -> dict:
    """Verify the OTP entered by the visitor. The valid OTP is 1234."""
    logger.info("nemo_verify_otp(phone=%s, otp=%s)", phone, otp)
    if otp == "1234":
        return {"verified": True}
    return {"verified": False, "message": "Invalid OTP"}


NEMO_TOOLS = [
    nemo_lookup_customer,
    nemo_create_customer,
    nemo_get_clinic_info,
    nemo_get_available_slots,
    nemo_get_appointments,
    nemo_book_slot,
    nemo_reschedule,
    nemo_cancel,
    nemo_send_otp,
    nemo_verify_otp,
]
