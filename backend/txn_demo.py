# Stage 3 transactions/isolation demo: three races between two travelers on one shared trip,
# run against the real API routes. Postgres only. Run from backend/:  uv run python txn_demo.py
#
# It signs up two throwaway accounts, creates a trip, and deletes all of it at the end.
# "Owner" holds a lock in a raw transaction to freeze time at the interesting moment, while
# "Friend" calls the API from another thread.
import secrets
import threading
import time

from fastapi.testclient import TestClient
from sqlalchemy import text

from db import IS_POSTGRES, engine
from main import app

HOLD = 3  # seconds the owner's transaction keeps the lock
REPORT_STATS = """
    SELECT COUNT(*) AS trips, SUM(num_activities) AS activities, SUM(est_total) AS cost
    FROM TripSummary WHERE trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = :me)
"""


def report_stats(conn, me):
    row = conn.execute(text(REPORT_STATS), {"me": me}).one()
    return f"{row.trips} trip, {row.activities} activities, ${row.cost} total"


def heading(text_):
    print(f"\n{'=' * 8} {text_} {'=' * (70 - len(text_))}")


def sign_up(name):
    client = TestClient(app)
    email = f"txn-demo-{secrets.token_hex(4)}@example.test"
    r = client.post("/api/auth/signup", json={"name": name, "email": email, "password": secrets.token_urlsafe(16)})
    r.raise_for_status()
    return client, r.json()["user_id"]


def edit_body(trip, **changes):
    """What the trip form sends: the trip as loaded, including its version, plus edits."""
    body = {k: trip[k] for k in ("title", "destination_id", "start_date", "end_date", "budget", "version")}
    body["travelers"] = [
        {"trip_traveler_id": t["trip_traveler_id"], "name": t["name"]} for t in trip["travelers"] if not t["is_owner"]
    ]
    body["itinerary"] = [
        {k: i[k] for k in ("activity_id", "day_number", "start_time", "end_time", "notes")} for i in trip["itinerary"]
    ]
    return body | changes


def in_background(fn):
    """Run fn in a thread; returns a function that waits for it and gives (result, seconds)."""
    out = {}

    def target():
        start = time.time()
        out["result"] = fn()
        out["seconds"] = time.time() - start

    thread = threading.Thread(target=target)
    thread.start()
    return lambda: (thread.join(), (out["result"], out["seconds"]))[1]


def main():
    if not IS_POSTGRES:
        raise SystemExit("txn_demo.py needs Postgres: SQLite has no row locks or isolation levels to show")

    owner, owner_id = sign_up("Demo Owner")
    friend, friend_id = sign_up("Demo Friend")
    toronto = next(d for d in owner.get("/api/destinations").json() if d["city"] == "Toronto")
    acts = owner.get(f"/api/activities?destination_id={toronto['destination_id']}").json()
    item = lambda a, day, start, end: {"activity_id": a["activity_id"], "day_number": day,  # noqa: E731
                                       "start_time": start, "end_time": end, "notes": None}
    trip_id = owner.post("/api/trips", json={
        "title": "Transaction demo trip", "destination_id": toronto["destination_id"],
        "start_date": "2026-12-18", "end_date": "2026-12-20", "budget": 400,
        "itinerary": [item(acts[0], 1, "10:00", "12:00")],
    }).json()["trip_id"]
    code = owner.get(f"/api/trips/{trip_id}").json()["invite"]["code"]
    friend.post("/api/invites/redeem", json={"code": code}).raise_for_status()
    print(f"Set up trip {trip_id}, shared by Demo Owner (user {owner_id}) and Demo Friend (user {friend_id})")

    try:
        # ---------------------------------------------------------------------------------
        heading("1. Two saves at once: the second waits for the first (FOR UPDATE)")
        trip = friend.get(f"/api/trips/{trip_id}").json()
        with engine.connect() as conn:
            tx = conn.begin()
            conn.execute(text("SELECT owner_id FROM Trips WHERE trip_id = :t FOR UPDATE"), {"t": trip_id})
            print(f"Owner's transaction: locked trip {trip_id} (a save in progress), holding it {HOLD} s")
            wait = in_background(lambda: friend.put(
                f"/api/trips/{trip_id}", json=edit_body(trip, budget=450)))
            time.sleep(HOLD)
            print("Owner's transaction: COMMIT")
            tx.commit()
        r, seconds = wait()
        print(f"Friend's save: HTTP {r.status_code} after waiting {seconds:.1f} s (it queued behind the lock)")

        # ---------------------------------------------------------------------------------
        heading("2. Saving an out-of-date form is refused (version check)")
        owner_view = owner.get(f"/api/trips/{trip_id}").json()
        friend_view = friend.get(f"/api/trips/{trip_id}").json()
        print(f"Both open the edit form at version {owner_view['version']}")
        r = owner.put(f"/api/trips/{trip_id}", json=edit_body(
            owner_view, itinerary=edit_body(owner_view)["itinerary"] + [item(acts[1], 2, "14:00", "16:00")]))
        print(f"Owner adds '{acts[1]['name']}' and saves: HTTP {r.status_code}, now version {r.json()['version']}")
        r = friend.put(f"/api/trips/{trip_id}", json=edit_body(friend_view, title="Friend's new title"))
        print(f"Friend saves the form loaded at version {friend_view['version']}: HTTP {r.status_code}")
        print(f"  \"{r.json()['detail']}\"")
        now = owner.get(f"/api/trips/{trip_id}").json()
        print(f"Trip now: title {now['title']!r}, {len(now['itinerary'])} activities: the owner's change survived")

        # ---------------------------------------------------------------------------------
        heading("3. Removed while waiting: the check runs after the lock")
        trip = friend.get(f"/api/trips/{trip_id}").json()
        with engine.connect() as conn:
            tx = conn.begin()
            conn.execute(text("SELECT owner_id FROM Trips WHERE trip_id = :t FOR UPDATE"), {"t": trip_id})
            conn.execute(text("DELETE FROM TripTravelers WHERE trip_id = :t AND user_id = :u"),
                         {"t": trip_id, "u": friend_id})
            print("Owner's transaction: locked the trip and removed Demo Friend (not committed yet)")
            wait = in_background(lambda: friend.put(
                f"/api/trips/{trip_id}", json=edit_body(trip, title="Sneaky edit")))
            time.sleep(HOLD)
            print("Owner's transaction: COMMIT")
            tx.commit()
        r, seconds = wait()
        print(f"Friend's save (started while still on the trip): HTTP {r.status_code} {r.json()['detail']!r} "
              f"after {seconds:.1f} s")
        print(f"Title is still {owner.get(f'/api/trips/{trip_id}').json()['title']!r}")

        # ---------------------------------------------------------------------------------
        heading("4. The report reads one snapshot (REPEATABLE READ)")
        with engine.connect().execution_options(isolation_level="REPEATABLE READ") as rr, \
             engine.connect() as rc:  # rc uses the app default, READ COMMITTED
            print(f"First read,  REPEATABLE READ: {report_stats(rr, owner_id)}")
            print(f"First read,  READ COMMITTED:  {report_stats(rc, owner_id)}")
            rc.commit()
            trip = owner.get(f"/api/trips/{trip_id}").json()
            owner.put(f"/api/trips/{trip_id}", json=edit_body(
                trip, itinerary=edit_body(trip)["itinerary"] + [item(acts[2], 3, "09:00", "10:00")]
            )).raise_for_status()
            print(f"Meanwhile the owner saves another activity ('{acts[2]['name']}')")
            print(f"Second read, REPEATABLE READ: {report_stats(rr, owner_id)}"
                  "  <- same as its first read")
            print(f"Second read, READ COMMITTED:  {report_stats(rc, owner_id)}"
                  "  <- sees the new activity")
    finally:
        owner.delete(f"/api/trips/{trip_id}")
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM Users WHERE user_id IN (:a, :b)"), {"a": owner_id, "b": friend_id})
        from index_demo import reset_id_sequences
        conn = engine.raw_connection()
        try:
            reset_id_sequences(conn)
        finally:
            conn.close()
        print("\nCleaned up: deleted the demo trip and both demo accounts.")


if __name__ == "__main__":
    main()
