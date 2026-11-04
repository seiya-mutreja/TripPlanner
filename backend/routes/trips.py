# Trip CRUD endpoints under /api/trips. See plan.md §4.
# Every write runs inside one `engine.begin()` block: it commits when the block finishes
# and rolls back if anything inside raises, so a trip is never half-saved.
from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from db import engine, fetch_all
from models import TripIn

router = APIRouter(prefix="/api")

INSERT_TRIP = """
    INSERT INTO Trips (title, traveler_id, destination_id, start_date, end_date, budget)
    VALUES (:title, :traveler_id, :destination_id, :start_date, :end_date, :budget)
    RETURNING trip_id
"""

UPDATE_TRIP = """
    UPDATE Trips
    SET title = :title, traveler_id = :traveler_id, destination_id = :destination_id,
        start_date = :start_date, end_date = :end_date, budget = :budget
    WHERE trip_id = :trip_id
"""

# Inserts the row only if the activity exists AND is in the trip's city.
# If it inserts nothing, the route raises and the whole transaction rolls back.
INSERT_ITEM = """
    INSERT INTO TripActivities (trip_id, activity_id, day_number, start_time, end_time, notes)
    SELECT :trip_id, a.activity_id, :day_number, :start_time, :end_time, :notes
    FROM Activities a
    WHERE a.activity_id = :activity_id AND a.destination_id = :destination_id
"""


def save_itinerary(conn, trip_id, trip):
    for item in trip.itinerary:
        params = item.params(trip_id) | {"destination_id": trip.destination_id}
        if conn.execute(text(INSERT_ITEM), params).rowcount == 0:
            raise HTTPException(
                400, f"Day {item.day_number}: that activity is not available in this trip's city"
            )


@router.get("/trips")
def list_trips():
    return fetch_all("SELECT * FROM TripSummary ORDER BY start_date")


@router.get("/trips/{trip_id}")
def get_trip(trip_id: int):
    trips = fetch_all(
        """
        SELECT trip_id, title, traveler_id, destination_id, start_date, end_date, budget
        FROM Trips
        WHERE trip_id = :trip_id
        """,
        {"trip_id": trip_id},
    )
    if not trips:
        raise HTTPException(404, "Trip not found")

    itinerary = fetch_all(
        """
        SELECT ta.trip_activity_id, ta.activity_id, a.name AS activity, a.est_cost,
               ta.day_number, ta.start_time, ta.end_time, ta.notes
        FROM TripActivities ta
        JOIN Activities a ON a.activity_id = ta.activity_id
        WHERE ta.trip_id = :trip_id
        ORDER BY ta.day_number, ta.start_time
        """,
        {"trip_id": trip_id},
    )
    return {**trips[0], "itinerary": itinerary}


@router.post("/trips", status_code=201)
def create_trip(trip: TripIn):
    try:
        with engine.begin() as conn:
            trip_id = conn.execute(text(INSERT_TRIP), trip.params()).scalar_one()
            save_itinerary(conn, trip_id, trip)
    except IntegrityError:
        raise HTTPException(409, "Could not save: unknown traveler or destination, or a clashing time slot")
    return {"trip_id": trip_id}


@router.put("/trips/{trip_id}")
def update_trip(trip_id: int, trip: TripIn):
    try:
        with engine.begin() as conn:
            result = conn.execute(text(UPDATE_TRIP), trip.params() | {"trip_id": trip_id})
            if result.rowcount == 0:
                raise HTTPException(404, "Trip not found")
            # Simplest correct way to edit the itinerary: drop the old rows, insert the submitted ones.
            conn.execute(text("DELETE FROM TripActivities WHERE trip_id = :trip_id"), {"trip_id": trip_id})
            save_itinerary(conn, trip_id, trip)
    except IntegrityError:
        raise HTTPException(409, "Could not save: unknown traveler or destination, or a clashing time slot")
    return {"trip_id": trip_id}


@router.delete("/trips/{trip_id}")
def delete_trip(trip_id: int):
    with engine.begin() as conn:
        # ON DELETE CASCADE removes the trip's TripActivities rows.
        result = conn.execute(text("DELETE FROM Trips WHERE trip_id = :trip_id"), {"trip_id": trip_id})
    if result.rowcount == 0:
        raise HTTPException(404, "Trip not found")
    return {"deleted": trip_id}
