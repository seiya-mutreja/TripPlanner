# Filtered report endpoint /api/report. See plan.md §5.
# The WHERE clause is assembled only from the fixed condition strings below;
# every user value is a bound parameter, never part of the SQL text.
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import bindparam, text

from auth import current_user
from db import IS_POSTGRES, engine
from models import MAX_ID, DbId

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])

# The report runs three queries (trips, stats, by category). At READ COMMITTED each would see the
# data as of its own start, so a trip saved between them could make the totals disagree with the
# list. REPEATABLE READ gives all three the same snapshot. The transaction only reads, so it never
# blocks a save and never fails with a serialization error. (SQLite: one connection, no setting.)
REPORT_SNAPSHOT = {"isolation_level": "REPEATABLE READ"} if IS_POSTGRES else {}

# Allowed sort orders. The `sort` parameter only picks a key; it never reaches the SQL text.
ORDER_BY = {
    "start_date": "s.start_date, s.trip_id",
    "est_total": "s.est_total DESC, s.trip_id",
    "budget": "s.budget DESC, s.trip_id",
    "num_days": "s.num_days DESC, s.trip_id",
    "title": "s.title, s.trip_id",
}


def build_filter(user_id, destination_id, traveler, category_ids, date_from, date_to, budget_min, budget_max):
    # Always limited to trips this user is on, whatever the filters say
    where = ["s.trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = :me)"]
    params = {"me": user_id}
    if destination_id is not None:
        where.append("s.destination_id = :dest")
        params["dest"] = destination_id
    if traveler:
        where.append(
            """EXISTS (SELECT 1 FROM TripTravelers tt
                       LEFT JOIN Users u ON u.user_id = tt.user_id
                       WHERE tt.trip_id = s.trip_id AND COALESCE(u.name, tt.display_name) = :trav)"""
        )
        params["trav"] = traveler
    # Date range keeps trips that overlap it (a Nov 28 - Dec 3 trip counts for November)
    if date_from:
        where.append("s.end_date >= :dfrom")
        params["dfrom"] = date_from.isoformat()
    if date_to:
        where.append("s.start_date <= :dto")
        params["dto"] = date_to.isoformat()
    if budget_min is not None:
        where.append("s.budget >= :bmin")
        params["bmin"] = budget_min
    if budget_max is not None:
        where.append("s.budget <= :bmax")
        params["bmax"] = budget_max
    if category_ids:
        # EXISTS keeps the whole trip, so its totals still count all of its activities
        where.append(
            """EXISTS (SELECT 1 FROM TripActivities ta
                       JOIN Activities a ON a.activity_id = ta.activity_id
                       WHERE ta.trip_id = s.trip_id AND a.category_id IN :cats)"""
        )
        params["cats"] = category_ids
    return " AND ".join(where), params


def run(conn, sql, params):
    stmt = text(sql)
    if "cats" in params:
        stmt = stmt.bindparams(bindparam("cats", expanding=True))  # one placeholder per id
    return conn.execute(stmt, params).mappings().all()


@router.get("/report")
def report(
    destination_id: int | None = Query(default=None, ge=1, le=MAX_ID),
    traveler: str | None = Query(default=None, max_length=100),
    category_ids: list[DbId] = Query(default=[]),
    date_from: date | None = None,
    date_to: date | None = None,
    budget_min: float | None = Query(default=None, ge=0, allow_inf_nan=False),
    budget_max: float | None = Query(default=None, ge=0, allow_inf_nan=False),
    sort: str = "start_date",
    user=Depends(current_user),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "'From' date must be on or before 'To' date")
    if budget_min is not None and budget_max is not None and budget_min > budget_max:
        raise HTTPException(400, "Minimum budget must not be more than maximum budget")
    if sort not in ORDER_BY:
        raise HTTPException(400, f"Unknown sort: {sort}")

    where, params = build_filter(
        user["user_id"], destination_id, traveler, category_ids, date_from, date_to, budget_min, budget_max
    )

    with engine.connect().execution_options(**REPORT_SNAPSHOT) as conn:
        trips = run(conn, f"SELECT * FROM TripSummary s WHERE {where} ORDER BY {ORDER_BY[sort]}", params)

        stats = run(
            conn,
            f"""
            WITH matching AS (SELECT * FROM TripSummary s WHERE {where})
            SELECT COUNT(*)                                             AS num_trips,
                   AVG(num_days)                                        AS avg_days,
                   AVG(est_total)                                       AS avg_cost,
                   SUM(num_activities) * 1.0 / NULLIF(SUM(num_days), 0) AS avg_activities_per_day,
                   100.0 * SUM(over_budget) / NULLIF(COUNT(*), 0)       AS pct_over_budget
            FROM matching
            """,
            params,
        )[0]

        by_category = run(
            conn,
            f"""
            WITH matching AS (SELECT * FROM TripSummary s WHERE {where})
            SELECT c.name, COUNT(*) AS num_activities, SUM(a.est_cost) AS total_cost
            FROM matching m
            JOIN TripActivities ta ON ta.trip_id    = m.trip_id
            JOIN Activities a      ON a.activity_id = ta.activity_id
            JOIN Categories c      ON c.category_id = a.category_id
            GROUP BY c.name
            ORDER BY total_cost DESC
            """,
            params,
        )

    return {"trips": trips, "stats": stats, "by_category": by_category}
