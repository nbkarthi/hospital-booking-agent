"""Import all models so SQLAlchemy discovers them."""

from models.base import Base
from models.business import Business
from models.clinic import Clinic
from models.staff import Staff
from models.customer import Customer
from models.slot import Slot
from models.appointment import Appointment
from models.staff_off_day import StaffOffDay

__all__ = [
    "Base",
    "Business",
    "Clinic",
    "Staff",
    "Customer",
    "Slot",
    "Appointment",
    "StaffOffDay",
]
