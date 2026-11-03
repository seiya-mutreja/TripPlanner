# Trip CRUD endpoints under /api/trips. See plan.md §4.
from fastapi import APIRouter

from routes.lookups import fetch_all

router = APIRouter(prefix="/api")


@router.get("/trips")
def list_trips():
    return fetch_all("SELECT * FROM TripSummary ORDER BY start_date")
