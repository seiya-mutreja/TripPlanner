# Dropdown/checkbox data endpoints: /api/destinations, /api/categories, /api/travelers, /api/activities. See plan.md §6.
from fastapi import APIRouter

from db import engine, text

router = APIRouter(prefix="/api")


def fetch_all(sql, params=None):
    with engine.connect() as conn:
        return conn.execute(text(sql), params or {}).mappings().all()


@router.get("/destinations")
def list_destinations():
    return fetch_all("SELECT destination_id, city, country FROM Destinations ORDER BY city")


@router.get("/categories")
def list_categories():
    return fetch_all("SELECT category_id, name FROM Categories ORDER BY name")


@router.get("/travelers")
def list_travelers():
    return fetch_all("SELECT traveler_id, name FROM Travelers ORDER BY name")


@router.get("/activities")
def list_activities(destination_id: int):
    return fetch_all(
        """
        SELECT activity_id, name, est_cost, duration_min
        FROM Activities
        WHERE destination_id = :dest
        ORDER BY name
        """,
        {"dest": destination_id},
    )
