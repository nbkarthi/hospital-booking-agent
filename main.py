"""ClearVision Eye Clinic — FastAPI app with Nemo booking agent."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from database import SessionLocal, engine
from models import Base
from nemo.router import router as nemo_router
from slot_generator import generate_slots

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created.")

    # Generate slots for the next 7 days
    db = SessionLocal()
    try:
        result = generate_slots(db)
        logger.info("Slot generation: %d created, %d skipped", result["created"], result["skipped"])
    finally:
        db.close()

    yield


app = FastAPI(
    title="ClearVision Eye Clinic",
    description="Hospital booking agent powered by Nemo AI",
    lifespan=lifespan,
)

app.include_router(nemo_router)

templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
def health():
    return {"status": "ok", "service": "hospital-booking-agent"}
