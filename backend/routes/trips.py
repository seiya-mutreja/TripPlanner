# Trip CRUD endpoints under /api/trips. See plan.md §4.
# Every write runs inside one `engine.begin()` block: it commits when the block finishes
# and rolls back if anything inside raises, so a trip is never half-saved.
#
# Who can do what: anyone who has joined a trip can view and edit it; only the owner can
# delete it or change its travelers. Anyone else gets a 404, as if it didn't exist.
#
# Joining: a one-time invite code is the only way onto someone else's trip. Emails aren't
# verified here, so an email address can't be trusted to grant access.
import re
import secrets
import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from auth import clear_failures, current_user, record_failure, token_hash, too_many_failures
from db import engine, fetch_all
from models import InviteRedeemIn, TripIn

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
    INSERT INTO TripTravelers (trip_id, display_name, user_id)
    VALUES (:trip_id, :display_name, :user_id)
"""

CLASH_MESSAGE = "Could not save: unknown destination or a clashing time slot"

INVITE_SECONDS = 14 * 24 * 60 * 60
# No 0/O or 1/I/L, so a code survives being read aloud. 12 characters is about 59 random bits.
INVITE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"

# Trips this user may see: the condition used by every read of a trip
VISIBLE_TO_USER = "trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = :user_id)"


def save_itinerary(conn, trip_id, trip):
    for item in trip.itinerary:
        params = item.params(trip_id) | {"destination_id": trip.destination_id}
        if conn.execute(text(INSERT_ITEM), params).rowcount == 0:
            raise HTTPException(
                400, f"Day {item.day_number}: that activity is not available in this trip's city"
            )


def save_companions(conn, trip_id, trip, owner_id):
    """Make the trip's companions match the form: remove, rename and add. Kept rows keep their
    link to an account and any unused invite code. The owner's own row is never touched."""
    existing = {
        row[0]
        for row in conn.execute(
            text(
                """
                SELECT trip_traveler_id FROM TripTravelers
                WHERE trip_id = :trip_id AND (user_id IS NULL OR user_id <> :owner_id)
                """
            ),
            {"trip_id": trip_id, "owner_id": owner_id},
        )
    }
    submitted = {t.trip_traveler_id for t in trip.travelers if t.trip_traveler_id is not None}
    if submitted - existing:
        raise HTTPException(400, "One of those travelers is no longer on this trip. Please reload.")

    for removed in existing - submitted:
        conn.execute(
            text("DELETE FROM TripTravelers WHERE trip_traveler_id = :id"), {"id": removed}
        )
    for t in trip.travelers:
        if t.trip_traveler_id is None:
            conn.execute(
                text(INSERT_TRAVELER), {"trip_id": trip_id, "display_name": t.name, "user_id": None}
            )
        else:
            conn.execute(
                text("UPDATE TripTravelers SET display_name = :name WHERE trip_traveler_id = :id"),
                {"name": t.name, "id": t.trip_traveler_id},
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


def traveler_view(t, owner_id, viewer_is_owner):
    """What the browser may see about a traveler. Invite details never leave the server,
    and only the owner sees who has joined."""
    view = {
        "trip_traveler_id": t["trip_traveler_id"],
        "name": t["name"],
        "is_owner": t["user_id"] == owner_id,
    }
    if viewer_is_owner:
        view["joined"] = t["user_id"] is not None
        view["invite_active"] = bool(t["invite_hash"]) and t["invite_expires_at"] > time.time()
    return view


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
        SELECT trip_traveler_id, display_name AS name, user_id, invite_hash, invite_expires_at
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
        "travelers": [traveler_view(t, trip["owner_id"], is_owner) for t in travelers],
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
                    "user_id": user["user_id"],
                },
            )
            save_companions(conn, trip_id, trip, user["user_id"])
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
                save_companions(conn, trip_id, trip, owner_id)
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


def normalize_code(code):
    """Accept a code however it was typed or pasted: lowercase, spaces, with or without dashes."""
    return re.sub(r"[^A-Z0-9]", "", code.upper())


@router.post("/trips/{trip_id}/travelers/{trip_traveler_id}/invite")
def create_invite(trip_id: int, trip_traveler_id: int, user=Depends(current_user)):
    """Make a new code for a traveler who hasn't joined. Replaces any earlier code.
    The code is returned only here: the database keeps just its hash."""
    code = "".join(secrets.choice(INVITE_ALPHABET) for _ in range(12))
    expires_at = int(time.time()) + INVITE_SECONDS
    with engine.begin() as conn:
        owner_id = trip_owner_or_404(conn, trip_id, user)
        if owner_id != user["user_id"]:
            raise HTTPException(403, "Only the person who created this trip can invite travelers")
        result = conn.execute(
            text(
                """
                UPDATE TripTravelers
                SET invite_hash = :hash, invite_expires_at = :expires_at
                WHERE trip_traveler_id = :id AND trip_id = :trip_id AND user_id IS NULL
                """
            ),
            {"hash": token_hash(code), "expires_at": expires_at, "id": trip_traveler_id, "trip_id": trip_id},
        )
        if result.rowcount == 0:
            raise HTTPException(400, "This traveler has already joined or is no longer on this trip")
    return {"code": f"{code[:4]}-{code[4:8]}-{code[8:]}", "expires_at": expires_at}


@router.post("/invites/redeem")
def redeem_invite(body: InviteRedeemIn, user=Depends(current_user)):
    failure_key = f"invite:{user['user_id']}"
    if too_many_failures(failure_key):
        raise HTTPException(429, "Too many failed attempts. Please try again in 15 minutes.")

    code_hash = token_hash(normalize_code(body.code))
    with engine.begin() as conn:
        # One statement, so two people submitting the same code can't both succeed
        trip_id = conn.execute(
            text(
                """
                UPDATE TripTravelers
                SET user_id = :me, invite_hash = NULL, invite_expires_at = NULL
                WHERE invite_hash = :hash AND invite_expires_at > :now AND user_id IS NULL
                  AND NOT EXISTS (SELECT 1 FROM TripTravelers mine
                                  WHERE mine.trip_id = TripTravelers.trip_id AND mine.user_id = :me)
                RETURNING trip_id
                """
            ),
            {"me": user["user_id"], "hash": code_hash, "now": int(time.time())},
        ).scalar_one_or_none()

    if trip_id is not None:
        clear_failures(failure_key)
        return {"trip_id": trip_id}

    # A valid code wasn't used: this user may already be on that trip. The code stays usable.
    already_on_trip = fetch_all(
        """
        SELECT mine.trip_id
        FROM TripTravelers invited
        JOIN TripTravelers mine ON mine.trip_id = invited.trip_id AND mine.user_id = :me
        WHERE invited.invite_hash = :hash AND invited.invite_expires_at > :now
        """,
        {"me": user["user_id"], "hash": code_hash, "now": int(time.time())},
    )
    if already_on_trip:
        raise HTTPException(409, "You're already on this trip")

    record_failure(failure_key)
    raise HTTPException(400, "That code isn't valid. It may have expired or already been used.")
