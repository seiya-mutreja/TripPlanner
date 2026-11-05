# Dropdown/checkbox data endpoints: /api/destinations, /api/categories, /api/travelers, /api/activities. See plan.md §6.
from fastapi import APIRouter, Depends, Query

from auth import current_user
from db import fetch_all
from models import MAX_ID

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])


@router.get("/destinations")
def list_destinations():
    return fetch_all("SELECT destination_id, city, country FROM Destinations ORDER BY city")


@router.get("/categories")
def list_categories():
    return fetch_all("SELECT category_id, name FROM Categories ORDER BY name")


@router.get("/travelers")
def list_travelers(user=Depends(current_user)):
    # Only people on this user's own trips, so the list can't be used to browse other users
    return fetch_all(
        """
        SELECT DISTINCT COALESCE(u.name, tt.display_name) AS name
        FROM TripTravelers tt
        LEFT JOIN Users u ON u.user_id = tt.user_id
        WHERE tt.trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = :user_id)
        ORDER BY name
        """,
        {"user_id": user["user_id"]},
    )


@router.get("/activities")
def list_activities(destination_id: int = Query(ge=1, le=MAX_ID)):
    return fetch_all(
        """
        SELECT activity_id, name, est_cost, duration_min
        FROM Activities
        WHERE destination_id = :dest
        ORDER BY name
        """,
        {"dest": destination_id},
    )
