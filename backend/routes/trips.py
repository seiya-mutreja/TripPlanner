# Trip CRUD endpoints under /api/trips. See plan.md §4.
# Every write runs inside one `engine.begin()` block: it commits when the block finishes
# and rolls back if anything inside raises, so a trip is never half-saved.
#
# Concurrency (plan.md §9). Several travelers can edit the same trip, so a write that changes
# an existing trip first locks the trip's row (lock_trip_or_404). A second save of the same trip
# waits until the first commits, instead of the two mixing their itinerary rows. Saves to
# different trips don't wait for each other. Then the version check refuses a save made from a
# form loaded before someone else's save, so one person's changes are never silently overwritten.
#
# Who can do what: anyone who has joined a trip can view and edit it; only the owner can
# delete it or change its travelers. Anyone else gets a 404, as if it didn't exist.
#
# Joining: each trip has one invite code, visible only to its owner, and it's the only way
# onto someone else's trip. Any number of people can use it (for group invites) until it
# expires after 24 hours or the owner replaces it.
# Emails aren't verified here, so an email address can't be trusted to grant access.
import re
import secrets
import time

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from auth import clear_failures, current_user, record_failure, too_many_failures
from db import IS_POSTGRES, engine, fetch_all
from models import MAX_ID, InviteRedeemIn, TripIn

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])

TripId = Annotated[int, Path(ge=1, le=MAX_ID)]

INSERT_TRIP = """
    INSERT INTO Trips (title, owner_id, destination_id, start_date, end_date, budget)
    VALUES (:title, :owner_id, :destination_id, :start_date, :end_date, :budget)
    RETURNING trip_id
"""

# Only succeeds if nobody has saved the trip since this form loaded it (optimistic check).
UPDATE_TRIP = """
    UPDATE Trips
    SET title = :title, destination_id = :destination_id,
        start_date = :start_date, end_date = :end_date, budget = :budget,
        version = version + 1
    WHERE trip_id = :trip_id AND version = :version
"""

# Postgres treats a bare text parameter in a SELECT list as text, and won't put text in a
# TIME column without a cast. SQLite has no TIME type (its CAST would turn '10:00' into the
# number 10), so there the times stay plain parameters, stored as 'HH:MM' text.
TIME_PARAM = "CAST(:{} AS TIME)" if IS_POSTGRES else ":{}"

# Inserts the row only if the activity exists AND is in the trip's city.
# If it inserts nothing, the route raises and the whole transaction rolls back.
INSERT_ITEM = f"""
    INSERT INTO TripActivities (trip_id, activity_id, day_number, start_time, end_time, notes)
    SELECT :trip_id, a.activity_id, :day_number,
           {TIME_PARAM.format("start_time")}, {TIME_PARAM.format("end_time")}, :notes
    FROM Activities a
    WHERE a.activity_id = :activity_id AND a.destination_id = :destination_id
"""

INSERT_TRAVELER = """
    INSERT INTO TripTravelers (trip_id, display_name, user_id)
    VALUES (:trip_id, :display_name, :user_id)
"""

CLASH_MESSAGE = "Could not save: unknown destination or a clashing time slot"
STALE_MESSAGE = (
    "Someone else saved changes to this trip while you were editing it. "
    "Reload the page to see their changes, then make yours again."
)

# Postgres row lock. SQLite has no FOR UPDATE: it already lets only one transaction write at a time.
FOR_UPDATE = " FOR UPDATE" if IS_POSTGRES else ""

INVITE_SECONDS = 24 * 60 * 60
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
    """Make the trip's companions match the form: remove, rename and add. Someone who has
    joined keeps their link and their account name. The owner's own row is never touched."""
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
                text(
                    """
                    UPDATE TripTravelers SET display_name = :name
                    WHERE trip_traveler_id = :id AND user_id IS NULL
                    """
                ),
                {"name": t.name, "id": t.trip_traveler_id},
            )


def lock_trip_or_404(conn, trip_id, user):
    """Lock the trip's row until this transaction ends, then return its owner_id if this user
    is on the trip; otherwise a 404.

    The lock comes first and the membership check second, as separate statements. Under READ
    COMMITTED each statement sees what was committed when it starts, so after waiting for the
    lock, the check sees the latest travelers. If the owner removed this user (or deleted the
    trip) while they waited, the save is refused instead of going through."""
    owner_id = conn.execute(
        text(f"SELECT owner_id FROM Trips WHERE trip_id = :trip_id{FOR_UPDATE}"),
        {"trip_id": trip_id},
    ).scalar_one_or_none()
    on_trip = owner_id is not None and conn.execute(
        text("SELECT 1 FROM TripTravelers WHERE trip_id = :trip_id AND user_id = :user_id"),
        {"trip_id": trip_id, "user_id": user["user_id"]},
    ).first()
    if not on_trip:
        raise HTTPException(404, "Trip not found")
    return owner_id


def traveler_view(t, owner_id, viewer_is_owner):
    """What the browser may see about a traveler. Only the owner sees who has joined."""
    view = {
        "trip_traveler_id": t["trip_traveler_id"],
        "name": t["name"],
        "is_owner": t["user_id"] == owner_id,
    }
    if viewer_is_owner:
        view["joined"] = t["user_id"] is not None
    return view


def hhmm(value):
    """A time as 'HH:MM'. Postgres returns datetime.time; SQLite returns the stored text."""
    return value.strftime("%H:%M") if hasattr(value, "strftime") else value


def format_code(code):
    return f"{code[:4]}-{code[4:8]}-{code[8:]}"


def new_invite():
    """A fresh code and its expiry, as bind parameters."""
    return {
        "new_code": "".join(secrets.choice(INVITE_ALPHABET) for _ in range(12)),
        "new_expires_at": int(time.time()) + INVITE_SECONDS,
    }


SET_NEW_INVITE = "invite_code = :new_code, invite_expires_at = :new_expires_at"


def current_invite(trip_id):
    """The trip's usable code, making a new one if it has none or it has expired."""
    with engine.begin() as conn:
        conn.execute(
            text(
                f"""
                UPDATE Trips SET {SET_NEW_INVITE}
                WHERE trip_id = :trip_id AND (invite_code IS NULL OR invite_expires_at <= :now)
                """
            ),
            new_invite() | {"trip_id": trip_id, "now": int(time.time())},
        )
        row = conn.execute(
            text("SELECT invite_code, invite_expires_at FROM Trips WHERE trip_id = :trip_id"),
            {"trip_id": trip_id},
        ).one()
    return {"code": format_code(row.invite_code), "expires_at": row.invite_expires_at}


@router.get("/trips")
def list_trips(user=Depends(current_user)):
    return fetch_all(
        f"SELECT * FROM TripSummary WHERE {VISIBLE_TO_USER} ORDER BY start_date",
        {"user_id": user["user_id"]},
    )


@router.get("/trips/{trip_id}")
def get_trip(trip_id: TripId, user=Depends(current_user)):
    trips = fetch_all(
        f"""
        SELECT trip_id, title, owner_id, destination_id, start_date, end_date, budget, version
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
        SELECT tt.trip_traveler_id, COALESCE(u.name, tt.display_name) AS name, tt.user_id
        FROM TripTravelers tt
        LEFT JOIN Users u ON u.user_id = tt.user_id
        WHERE tt.trip_id = :trip_id
        ORDER BY tt.trip_traveler_id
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
        "itinerary": [
            {**item, "start_time": hhmm(item["start_time"]), "end_time": hhmm(item["end_time"])}
            for item in itinerary
        ],
        **({"invite": current_invite(trip_id)} if is_owner else {}),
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
                {"trip_id": trip_id, "display_name": None, "user_id": user["user_id"]},
            )
            save_companions(conn, trip_id, trip, user["user_id"])
            save_itinerary(conn, trip_id, trip)
    except IntegrityError:
        raise HTTPException(409, CLASH_MESSAGE)
    return {"trip_id": trip_id}


@router.put("/trips/{trip_id}")
def update_trip(trip_id: TripId, trip: TripIn, user=Depends(current_user)):
    if trip.version is None:
        raise HTTPException(400, "Missing the trip's version. Please reload the page.")
    try:
        with engine.begin() as conn:
            owner_id = lock_trip_or_404(conn, trip_id, user)
            updated = conn.execute(
                text(UPDATE_TRIP), trip.params() | {"trip_id": trip_id, "version": trip.version}
            ).rowcount
            if updated == 0:
                raise HTTPException(409, STALE_MESSAGE)
            # Simplest correct way to edit the itinerary: drop the old rows, insert the submitted ones.
            conn.execute(text("DELETE FROM TripActivities WHERE trip_id = :trip_id"), {"trip_id": trip_id})
            save_itinerary(conn, trip_id, trip)
            # Companions can edit the trip, but only the owner can change who's on it
            if owner_id == user["user_id"]:
                save_companions(conn, trip_id, trip, owner_id)
    except IntegrityError:
        raise HTTPException(409, CLASH_MESSAGE)
    return {"trip_id": trip_id, "version": trip.version + 1}


@router.delete("/trips/{trip_id}")
def delete_trip(trip_id: TripId, user=Depends(current_user)):
    with engine.begin() as conn:
        owner_id = lock_trip_or_404(conn, trip_id, user)
        if owner_id != user["user_id"]:
            raise HTTPException(403, "Only the person who created this trip can delete it")
        # ON DELETE CASCADE removes the trip's TripActivities and TripTravelers rows.
        conn.execute(text("DELETE FROM Trips WHERE trip_id = :trip_id"), {"trip_id": trip_id})
    return {"deleted": trip_id}


def normalize_code(code):
    """Accept a code however it was typed or pasted: lowercase, spaces, with or without dashes."""
    return re.sub(r"[^A-Z0-9]", "", code.upper())


@router.post("/trips/{trip_id}/invite")
def refresh_invite(trip_id: TripId, user=Depends(current_user)):
    """Replace the trip's code. The old one stops working immediately."""
    with engine.begin() as conn:
        owner_id = lock_trip_or_404(conn, trip_id, user)
        if owner_id != user["user_id"]:
            raise HTTPException(403, "Only the person who created this trip can see its invite code")
        conn.execute(
            text(f"UPDATE Trips SET {SET_NEW_INVITE} WHERE trip_id = :trip_id"),
            new_invite() | {"trip_id": trip_id},
        )
    return current_invite(trip_id)


@router.post("/invites/redeem")
def redeem_invite(body: InviteRedeemIn, user=Depends(current_user)):
    failure_key = f"invite:{user['user_id']}"
    if too_many_failures(failure_key):
        raise HTTPException(429, "Too many failed attempts. Please try again in 15 minutes.")

    code = normalize_code(body.code)
    now = int(time.time())
    try:
        with engine.begin() as conn:
            # No display_name: they appear under their own account name, read from Users
            trip_id = conn.execute(
                text(
                    """
                    INSERT INTO TripTravelers (trip_id, display_name, user_id)
                    SELECT t.trip_id, NULL, :me
                    FROM Trips t
                    WHERE t.invite_code = :code AND t.invite_expires_at > :now
                      AND NOT EXISTS (SELECT 1 FROM TripTravelers mine
                                      WHERE mine.trip_id = t.trip_id AND mine.user_id = :me)
                    RETURNING trip_id
                    """
                ),
                {"me": user["user_id"], "code": code, "now": now},
            ).scalar_one_or_none()
    except IntegrityError:  # the same user submitted twice at once: UNIQUE (trip_id, user_id)
        raise HTTPException(409, "You're already on this trip")

    if trip_id is not None:
        clear_failures(failure_key)
        return {"trip_id": trip_id}

    # A valid code that added no one: this user is already on that trip.
    already_on_trip = fetch_all(
        """
        SELECT t.trip_id
        FROM Trips t
        JOIN TripTravelers mine ON mine.trip_id = t.trip_id AND mine.user_id = :me
        WHERE t.invite_code = :code AND t.invite_expires_at > :now
        """,
        {"me": user["user_id"], "code": code, "now": now},
    )
    if already_on_trip:
        raise HTTPException(409, "You're already on this trip")

    record_failure(failure_key)
    raise HTTPException(400, "That code isn't valid. It may have expired or already been used.")
