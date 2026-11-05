# Trip CRUD endpoints under /api/trips. See plan.md §4.
# Every write runs inside one `engine.begin()` block: it commits when the block finishes
# and rolls back if anything inside raises, so a trip is never half-saved.
#
# Who can do what: anyone on a trip with an account can view and edit it; only the owner
# can delete it or change its travelers. Anyone else gets a 404, as if it didn't exist.
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from auth import current_user
from db import engine, fetch_all
from models import TripIn

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])

INSERT_TRIP = """
    INSERT INTO Trips (title, owner_id, destination_id, start_date, end_date, budget)
    VALUES (:title, :owner_id, :destination_id, :start_date, :end_date, :budget)
    RETURNING trip_id
"""

UPDATE_TRIP = """
    UPDATE Trips
    SET title = :title, destination_id = :destination_id,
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

INSERT_TRAVELER = """
    INSERT INTO TripTravelers (trip_id, display_name, email, user_id)
    VALUES (:trip_id, :display_name, :email, :user_id)
"""

CLASH_MESSAGE = "Could not save: unknown destination, a clashing time slot, or a repeated traveler"

# Trips this user may see: the condition used by every read of a trip
VISIBLE_TO_USER = "trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = :user_id)"


def save_itinerary(conn, trip_id, trip):
    for item in trip.itinerary:
        params = item.params(trip_id) | {"destination_id": trip.destination_id}
        if conn.execute(text(INSERT_ITEM), params).rowcount == 0:
            raise HTTPException(
                400, f"Day {item.day_number}: that activity is not available in this trip's city"
            )


def save_companions(conn, trip_id, trip, user):
    """Insert the submitted companions. An email belonging to an account links to it."""
    for t in trip.travelers:
        if t.email == user["email"]:
            raise HTTPException(400, "You're already on this trip, so you don't need to add yourself")
        linked = None
        if t.email:
            linked = conn.execute(
                text("SELECT user_id FROM Users WHERE email = :email"), {"email": t.email}
            ).scalar_one_or_none()
        conn.execute(
            text(INSERT_TRAVELER),
            {"trip_id": trip_id, "display_name": t.name, "email": t.email, "user_id": linked},
        )


def trip_owner_or_404(conn, trip_id, user):
    """The trip's owner_id if this user is on the trip; otherwise a 404."""
    owner_id = conn.execute(
        text(f"SELECT owner_id FROM Trips WHERE trip_id = :trip_id AND {VISIBLE_TO_USER}"),
        {"trip_id": trip_id, "user_id": user["user_id"]},
    ).scalar_one_or_none()
    if owner_id is None:
        raise HTTPException(404, "Trip not found")
    return owner_id


@router.get("/trips")
def list_trips(user=Depends(current_user)):
    return fetch_all(
        f"SELECT * FROM TripSummary WHERE {VISIBLE_TO_USER} ORDER BY start_date",
        {"user_id": user["user_id"]},
    )


@router.get("/trips/{trip_id}")
def get_trip(trip_id: int, user=Depends(current_user)):
    trips = fetch_all(
        f"""
        SELECT trip_id, title, owner_id, destination_id, start_date, end_date, budget
        FROM Trips
        WHERE trip_id = :trip_id AND {VISIBLE_TO_USER}
        """,
        {"trip_id": trip_id, "user_id": user["user_id"]},
    )
    if not trips:
        raise HTTPException(404, "Trip not found")
    trip = trips[0]
    is_owner = trip["owner_id"] == user["user_id"]

    travelers = fetch_all(
        """
        SELECT trip_traveler_id, display_name AS name, email, user_id
        FROM TripTravelers
        WHERE trip_id = :trip_id
        ORDER BY trip_traveler_id
        """,
        {"trip_id": trip_id},
    )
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
    return {
        **trip,
        "is_owner": is_owner,
        # Companions' emails go only to the owner who entered them. Whether a traveler has an
        # account is never sent, so adding an email can't be used to test who has signed up.
        "travelers": [
            {
                "trip_traveler_id": t["trip_traveler_id"],
                "name": t["name"],
                "email": t["email"] if is_owner else None,
                "is_owner": t["user_id"] == trip["owner_id"],
            }
            for t in travelers
        ],
        "itinerary": itinerary,
    }


@router.post("/trips", status_code=201)
def create_trip(trip: TripIn, user=Depends(current_user)):
    try:
        with engine.begin() as conn:
            trip_id = conn.execute(
                text(INSERT_TRIP), trip.params() | {"owner_id": user["user_id"]}
            ).scalar_one()
            conn.execute(
                text(INSERT_TRAVELER),
                {
                    "trip_id": trip_id,
                    "display_name": user["name"],
                    "email": user["email"],
                    "user_id": user["user_id"],
                },
            )
            save_companions(conn, trip_id, trip, user)
            save_itinerary(conn, trip_id, trip)
    except IntegrityError:
        raise HTTPException(409, CLASH_MESSAGE)
    return {"trip_id": trip_id}


@router.put("/trips/{trip_id}")
def update_trip(trip_id: int, trip: TripIn, user=Depends(current_user)):
    try:
        with engine.begin() as conn:
            owner_id = trip_owner_or_404(conn, trip_id, user)
            conn.execute(text(UPDATE_TRIP), trip.params() | {"trip_id": trip_id})
            # Simplest correct way to edit the itinerary: drop the old rows, insert the submitted ones.
            conn.execute(text("DELETE FROM TripActivities WHERE trip_id = :trip_id"), {"trip_id": trip_id})
            save_itinerary(conn, trip_id, trip)
            # Companions can edit the trip, but only the owner can change who's on it
            if owner_id == user["user_id"]:
                conn.execute(
                    text(
                        """
                        DELETE FROM TripTravelers
                        WHERE trip_id = :trip_id AND (user_id IS NULL OR user_id <> :owner_id)
                        """
                    ),
                    {"trip_id": trip_id, "owner_id": owner_id},
                )
                save_companions(conn, trip_id, trip, user)
    except IntegrityError:
        raise HTTPException(409, CLASH_MESSAGE)
    return {"trip_id": trip_id}


@router.delete("/trips/{trip_id}")
def delete_trip(trip_id: int, user=Depends(current_user)):
    with engine.begin() as conn:
        owner_id = trip_owner_or_404(conn, trip_id, user)
        if owner_id != user["user_id"]:
            raise HTTPException(403, "Only the person who created this trip can delete it")
        # ON DELETE CASCADE removes the trip's TripActivities and TripTravelers rows.
        conn.execute(text("DELETE FROM Trips WHERE trip_id = :trip_id"), {"trip_id": trip_id})
    return {"deleted": trip_id}
