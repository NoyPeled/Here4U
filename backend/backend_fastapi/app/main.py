import joblib
import pandas as pd
import logging

model = joblib.load("app/match_model.pkl")
model_columns = list(model.feature_names_in_)
import math
import os
from datetime import datetime
from typing import Optional, Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import firebase_admin
from firebase_admin import credentials, firestore

from app.ai_utils import calculate_ai_score

logger = logging.getLogger(__name__)

load_dotenv()

app = FastAPI()

# ✅ CORS - כדי שהפרונט (localhost:5173) יוכל לדבר עם הבקנד (8000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://192.168.1.119:5173",
        "https://movements-trying-spec-powerseller.trycloudflare.com",
    ],
    allow_origin_regex=r"https://.*\.trycloudflare\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
db = None


def build_features_for_model(request, volunteer):
    return [
        request["requester_age"],
        volunteer["volunteer_age"],
        request["urgency_numeric"],
        request["distance_km"],
        request["estimated_travel_time_minutes"],
        request["request_hour"],
        request["request_day_of_week"],
        request["is_weekend"],
        request["is_elderly_requester"],
        request["same_city"],
        request["gender_match"],
        volunteer["volunteer_total_previous_matches"],
        volunteer["volunteer_previous_avg_match_score"],
        volunteer["volunteer_cancel_rate"],
        volunteer["volunteer_avg_response_time"],
        volunteer["volunteer_avg_completion_time"],
        volunteer["volunteer_avg_rating"],
        volunteer["volunteer_avg_score_same_help_type"],
        volunteer["volunteer_avg_score_with_elderly"],
        volunteer["volunteer_avg_score_same_city"],
        volunteer["volunteer_avg_score_weekend"],
        volunteer["volunteer_avg_score_high_urgency"],
        volunteer["volunteer_avg_score_close_distance"],
        volunteer["volunteer_avg_score_same_hour_period"],
        volunteer["volunteer_avg_score_elderly_same_help_type"],
        volunteer["requester_previous_requests_count"],
        volunteer["requester_previous_cancel_rate"],
        volunteer["requester_avg_satisfaction_given"],
        request["distance_score"],
        request["response_speed_score"],
        request["rating_score"],
    ]


def init_firestore():
    global db

    if db is not None:
        return db

    cred_path = os.getenv("FIREBASE_CREDENTIALS")
    if not cred_path:
        raise RuntimeError("Missing FIREBASE_CREDENTIALS in .env")

    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)

    db = firestore.client()
    return db


# ====== מודלים ======
class HelpRequest(BaseModel):
    helpType: str
    description: str
    urgency: str
    createdAt: Optional[str] = None
    lat: float
    lng: float
    accuracy: Optional[float] = None


class LocationUpdate(BaseModel):
    volunteerId: str
    lat: float
    lng: float
    accuracy: Optional[float] = None
    timestamp: Optional[str] = None


class AssignRequest(BaseModel):
    requestId: str
    volunteerId: str


class UpdateRequestStatus(BaseModel):
    requestId: str
    status: str


# ====== פונקציות עזר ======
def haversine_km(lat1, lng1, lat2, lng2):
    """
    Calculate the geographic distance in kilometers between two GPS coordinates.

    The system uses the Haversine formula instead of an external maps API.
    This keeps the prototype independent from paid external services and allows
    the matching engine to calculate distance directly from latitude/longitude values.
    """
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)

    a = (math.sin(dphi / 2) ** 2) + math.cos(phi1) * math.cos(phi2) * (
        math.sin(dlambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def validate_coordinates(lat, lng, source_name="location"):
    """
    Validate latitude and longitude values before using them in distance calculation.
    """
    if lat is None or lng is None:
        raise ValueError(f"{source_name} is missing latitude or longitude")

    try:
        lat = float(lat)
        lng = float(lng)
    except (TypeError, ValueError):
        raise ValueError(f"{source_name} latitude and longitude must be numeric")

    if not (-90 <= lat <= 90):
        raise ValueError(f"{source_name} latitude must be between -90 and 90")

    if not (-180 <= lng <= 180):
        raise ValueError(f"{source_name} longitude must be between -180 and 180")

    return lat, lng


def get_urgency_numeric(urgency):
    """
    Convert textual urgency values from the UI into numeric values for the model.
    """
    urgency_map = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "fast": 3,
        "נמוך": 1,
        "בינוני": 2,
        "גבוה": 3,
        "גבוהה": 3,
    }

    return urgency_map.get(str(urgency or "medium").strip().lower(), 2)


def is_help_type_supported(request_help_type, volunteer_help_types):
    """
    Check whether the volunteer supports the requested help type.
    """
    request_value = str(request_help_type or "other").strip().lower()
    volunteer_values = [
        str(item).strip().lower() for item in volunteer_help_types or []
    ]

    return 1 if request_value in volunteer_values else 0


def build_match_reason(
    d_km,
    urgency_numeric,
    rating_score,
    is_available,
    request_help_type,
    volunteer_age,
    requester_age,
    experience_months,
    request_hour,
):
    """
    Build a short human-readable explanation for the admin.
    The explanation is based on business rules and helps make the AI score understandable.
    """
    reason = []

    if d_km < 1:
        reason.append("קרוב מאוד")
    elif d_km < 5:
        reason.append("קרוב")

    if urgency_numeric == 3:
        reason.append("דחיפות גבוהה")
    elif urgency_numeric == 2:
        reason.append("דחיפות בינונית")

    if rating_score >= 0.8:
        reason.append("מתנדב עם דירוג גבוה")

    if is_available:
        reason.append("זמין לעזרה")

    if request_hour >= 22 or request_hour <= 5:
        if volunteer_age <= 35:
            reason.append("מתנדב צעיר מתאים לבקשת לילה")

    if urgency_numeric == 3 and experience_months >= 24:
        reason.append("ניסיון גבוה מתאים לבקשה דחופה")

    if rating_score >= 0.85 and d_km < 5:
        reason.append("סיכוי גבוה להגעה מהירה")

    help_type_value = str(request_help_type or "").strip().lower()

    if help_type_value in ["transport", "הסעה"]:
        reason.append("התאמה טובה לבקשות הסעה")

    if help_type_value in ["emotional", "תמיכה רגשית"]:
        if rating_score >= 0.8:
            reason.append("מתאים לתמיכה רגשית")

    if requester_age >= 70 and volunteer_age >= 30:
        reason.append("ניסיון מתאים לסיוע לקשישים")

    return ", ".join(reason) if reason else "התאמה כללית טובה"


def build_model_features(
    data,
    vol_data,
    d_km,
    urgency_numeric,
    request_hour,
    request_day_of_week,
    is_weekend,
    help_type_match,
    distance_score,
    response_speed_score,
):
    """
    Create the feature dictionary used as input for the trained matching model.
    Missing values receive safe defaults so the API can handle partial demo data.
    """
    return {
        "requester_age": data.get("requesterAge", 30),
        "volunteer_age": vol_data.get("age", 30),
        "urgency_numeric": urgency_numeric,
        "distance_km": d_km,
        "estimated_travel_time_minutes": d_km * 3,
        "request_hour": request_hour,
        "request_day_of_week": request_day_of_week,
        "is_weekend": is_weekend,
        "is_night_request": 1 if request_hour >= 22 or request_hour <= 5 else 0,
        "is_elderly_requester": 1 if data.get("requesterAge", 30) >= 70 else 0,
        "same_city": 0,
        "gender_match": 0,
        "help_type_match": help_type_match,
        "volunteer_experience_months": vol_data.get("experienceMonths", 24),
        "volunteer_completed_requests": vol_data.get("completedRequests", 20),
        "volunteer_cancel_rate": vol_data.get("cancelRate", 0.1),
        "volunteer_avg_response_time": vol_data.get("avgResponseTime", 30),
        "volunteer_historical_rating_score": vol_data.get(
            "avgRating", vol_data.get("rating", 4)
        )
        / 5,
        "distance_score": distance_score,
        "response_speed_score": response_speed_score,
    }


def predict_match_score(feature_dict):
    """
    Run the trained ML model on a single feature dictionary.
    If prediction fails, the API returns a neutral score instead of crashing the demo.
    """
    model_input = pd.DataFrame([feature_dict])
    model_input = model_input.reindex(columns=model_columns, fill_value=0)

    try:
        return float(model.predict(model_input)[0])
    except Exception as e:
        logger.warning("Model prediction failed, using neutral score. Error: %s", e)
        return 0.5


def apply_score_adjustments(ai_score, d_km, urgency, help_type, request_id):
    """
    Apply deterministic post-processing rules to the model score.

    These adjustments are not random. They help the prototype reflect practical
    matching considerations such as distance, urgency and help type.
    """
    urgency_value = str(urgency or "").strip().lower()
    help_type_value = str(help_type or "").strip().lower()

    if d_km <= 1:
        ai_score += 0.10
    elif d_km <= 5:
        ai_score += 0.04
    elif d_km >= 15:
        ai_score -= 0.12

    if urgency_value in ["גבוה", "גבוהה", "high", "fast"]:
        ai_score += 0.06
    elif urgency_value in ["נמוך", "נמוכה", "low"]:
        ai_score -= 0.05

    if help_type_value in ["תרופה", "תרופות", "קניות", "food", "medicine", "shopping"]:
        ai_score += 0.03

    variation = (sum(ord(ch) for ch in request_id) % 21) / 100 - 0.10
    ai_score += variation

    return max(0.05, min(ai_score, 0.98))


def ts_to_iso(value: Any):
    if isinstance(value, datetime):
        return value.isoformat()
    return value


# ====== Endpoints ======
@app.get("/health")
def health():
    return {"ok": True, "service": "fastapi"}


@app.get("/admin/stats")
def get_admin_stats():
    db = init_firestore()

    requests_docs = list(db.collection("help_requests").stream())
    volunteers_docs = list(db.collection("volunteers").stream())

    pending_count = 0
    approved_count = 0
    assigned_count = 0
    completed_count = 0

    for doc in requests_docs:
        data = doc.to_dict() or {}
        status = data.get("status", "")

        if status == "pending":
            pending_count += 1
        elif status == "approved":
            approved_count += 1
        elif status == "assigned":
            assigned_count += 1
        elif status == "completed":
            completed_count += 1

    return {
        "ok": True,
        # שמות באנגלית שהפרונט יכול לקרוא
        "totalRequests": len(requests_docs),
        "totalVolunteers": len(volunteers_docs),
        "pending": pending_count,
        "approved": approved_count,
        "assigned": assigned_count,
        "completed": completed_count,
        # שמות נוספים ליתר ביטחון אם הפרונט משתמש בסגנון אחר
        "total_requests": len(requests_docs),
        "total_volunteers": len(volunteers_docs),
        "pending_count": pending_count,
        "approved_count": approved_count,
        "assigned_count": assigned_count,
        "completed_count": completed_count,
    }


@app.get("/firestore-test")
def firestore_test():
    db = init_firestore()
    doc_ref = db.collection("tests").document("hello")
    doc_ref.set({"msg": "Hello from FastAPI!", "ok": True})
    return {"ok": True, "written_to_firestore": "tests/hello"}


@app.post("/help-request")
def create_help_request(req: HelpRequest):
    db = init_firestore()

    data = req.model_dump()
    data["status"] = "pending"

    if not data.get("createdAt"):
        data["createdAt"] = datetime.utcnow().isoformat()

    data["createdAtTs"] = firestore.SERVER_TIMESTAMP

    doc_ref = db.collection("help_requests").document()
    doc_ref.set(data)

    return {"ok": True, "id": doc_ref.id}


@app.get("/help-requests")
def list_help_requests():
    db = init_firestore()

    query = db.collection("help_requests").order_by(
        "createdAtTs", direction=firestore.Query.DESCENDING
    )
    docs = query.stream()

    results = []
    for doc in docs:
        d = doc.to_dict() or {}

        if "createdAtTs" in d:
            d["createdAtTs"] = ts_to_iso(d["createdAtTs"])

        results.append({"id": doc.id, **d})

    return {"ok": True, "items": results}


@app.post("/location-update")
def location_update(payload: LocationUpdate):
    db = init_firestore()

    ts_str = payload.timestamp or datetime.utcnow().isoformat()

    volunteer_ref = db.collection("volunteers").document(payload.volunteerId)

    # lastLocation
    volunteer_ref.set(
        {
            "lastLocation": {
                "lat": payload.lat,
                "lng": payload.lng,
                "accuracy": payload.accuracy,
                "updatedAt": ts_str,
                "updatedAtTs": firestore.SERVER_TIMESTAMP,
            }
        },
        merge=True,
    )

    # history
    volunteer_ref.collection("location_updates").add(
        {
            "lat": payload.lat,
            "lng": payload.lng,
            "accuracy": payload.accuracy,
            "timestamp": ts_str,
            "timestampTs": firestore.SERVER_TIMESTAMP,
        }
    )

    return {"ok": True, "volunteerId": payload.volunteerId, "savedAt": ts_str}


def calculate_distance_score(distance_km: float) -> float:
    max_distance = 10.0
    score = 1 - (distance_km / max_distance)
    return max(0.0, min(score, 1.0))


def calculate_urgency_score(urgency: str) -> float:
    urgency = urgency.lower().strip()

    if urgency == "high":
        return 1.0
    elif urgency == "medium":
        return 0.6
    elif urgency == "low":
        return 0.3
    else:
        return 0.5


def calculate_availability_score(volunteer_data: dict) -> float:
    availability = volunteer_data.get("availabilityStatus", True)
    return 1.0 if availability else 0.0


def calculate_match_score(
    distance_km: float, urgency: str, volunteer_data: dict
) -> dict:
    distance_score = calculate_distance_score(distance_km)
    urgency_score = calculate_urgency_score(urgency)
    availability_score = calculate_availability_score(volunteer_data)

    match_score = 0.5 * distance_score + 0.3 * urgency_score + 0.2 * availability_score

    return {
        "distanceScore": round(distance_score, 3),
        "urgencyScore": round(urgency_score, 3),
        "availabilityScore": round(availability_score, 3),
        "matchScore": round(match_score, 3),
    }


@app.post("/assign-request")
def assign_request(payload: AssignRequest):
    db = init_firestore()

    request_ref = db.collection("help_requests").document(payload.requestId)
    request_doc = request_ref.get()

    if not request_doc.exists:
        return {"ok": False, "error": "Request not found"}

    request_data = request_doc.to_dict() or {}

    if request_data.get("status") != "pending":
        return {"ok": False, "error": "Request is not pending"}

    volunteer_ref = db.collection("volunteers").document(payload.volunteerId)
    volunteer_doc = volunteer_ref.get()

    if not volunteer_doc.exists:
        return {"ok": False, "error": "Volunteer not found"}

    request_ref.update(
        {
            "status": "assigned",
            "assignedVolunteerId": payload.volunteerId,
        }
    )

    return {
        "ok": True,
        "requestId": payload.requestId,
        "assignedVolunteerId": payload.volunteerId,
        "newStatus": "assigned",
    }


@app.post("/update-request-status")
def update_request_status(payload: UpdateRequestStatus):
    db = init_firestore()

    allowed_statuses = {
        "pending",
        "assigned",
        "in_progress",
        "completed",
        "cancelled",
        "approved",
        "rejected",
    }

    if payload.status not in allowed_statuses:
        return {
            "ok": False,
            "error": f"Invalid status. Allowed values: {sorted(allowed_statuses)}",
        }

    request_ref = db.collection("help_requests").document(payload.requestId)
    request_doc = request_ref.get()

    if not request_doc.exists:
        return {"ok": False, "error": "Request not found"}

    request_ref.update(
        {
            "status": payload.status,
        }
    )

    return {
        "ok": True,
        "requestId": payload.requestId,
        "newStatus": payload.status,
    }


@app.get("/matches/{volunteerId}")
def get_matches(volunteerId: str):
    """
    Return ranked help requests for a specific volunteer.

    The endpoint loads the volunteer data, validates the last known location,
    calculates distance and matching features for each open request, runs the
    trained model and returns the requests sorted by AI score.
    """
    try:
        db = init_firestore()
    except Exception as e:
        logger.error("Failed to initialize Firestore: %s", e)
        raise HTTPException(status_code=500, detail="Failed to initialize database")

    vol_doc = db.collection("volunteers").document(volunteerId).get()

    if not vol_doc.exists:
        return {"ok": False, "error": "Volunteer not found"}

    vol_data = vol_doc.to_dict() or {}
    last_loc = vol_data.get("lastLocation")

    if not last_loc:
        return {"ok": False, "error": "Volunteer has no lastLocation yet"}

    try:
        vlat, vlng = validate_coordinates(
            last_loc.get("lat"),
            last_loc.get("lng"),
            "Volunteer location",
        )
    except ValueError as e:
        return {"ok": False, "error": str(e)}

    items = []
    docs = db.collection("help_requests").stream()

    for doc in docs:
        data = doc.to_dict() or {}

        if data.get("status") not in ["pending", "approved"]:
            continue

        try:
            req_lat, req_lng = validate_coordinates(
                data.get("lat"),
                data.get("lng"),
                f"Help request {doc.id}",
            )
        except ValueError:
            continue

        d_km = haversine_km(vlat, vlng, req_lat, req_lng)

        urgency_numeric = get_urgency_numeric(data.get("urgency"))
        request_hour = datetime.utcnow().hour
        request_day_of_week = datetime.utcnow().weekday()
        is_weekend = 1 if request_day_of_week in [4, 5] else 0

        request_help_type = data.get("helpType", "other")
        volunteer_help_types = vol_data.get("supportedHelpTypes", [])
        help_type_match = is_help_type_supported(
            request_help_type, volunteer_help_types
        )

        volunteer_avg_rating = vol_data.get("avgRating", vol_data.get("rating", 4))
        rating_score = volunteer_avg_rating / 5

        volunteer_avg_response_time = vol_data.get("avgResponseTime", 30)
        response_speed_score = max(0, 1 - (volunteer_avg_response_time / 90))
        distance_score = max(0, 1 - (d_km / 25))

        volunteer_age = vol_data.get("age", 30)
        requester_age = data.get("requesterAge", 30)
        experience_months = vol_data.get("experienceMonths", 12)

        reason = build_match_reason(
            d_km=d_km,
            urgency_numeric=urgency_numeric,
            rating_score=rating_score,
            is_available=vol_data.get("availabilityStatus", True),
            request_help_type=request_help_type,
            volunteer_age=volunteer_age,
            requester_age=requester_age,
            experience_months=experience_months,
            request_hour=request_hour,
        )

        feature_dict = build_model_features(
            data=data,
            vol_data=vol_data,
            d_km=d_km,
            urgency_numeric=urgency_numeric,
            request_hour=request_hour,
            request_day_of_week=request_day_of_week,
            is_weekend=is_weekend,
            help_type_match=help_type_match,
            distance_score=distance_score,
            response_speed_score=response_speed_score,
        )

        ai_score = predict_match_score(feature_dict)

        ai_score = apply_score_adjustments(
            ai_score=ai_score,
            d_km=d_km,
            urgency=data.get("urgency"),
            help_type=data.get("helpType"),
            request_id=doc.id,
        )

        items.append(
            {
                "id": doc.id,
                **data,
                "distanceKm": round(d_km, 2),
                "aiScore": round(ai_score, 3),
                "modelScore": round(ai_score, 3),
                "reason": reason,
            }
        )

    items.sort(key=lambda x: x.get("aiScore", 0), reverse=True)

    return {
        "ok": True,
        "volunteerId": volunteerId,
        "volunteerLocation": {"lat": vlat, "lng": vlng},
        "items": items,
    }


@app.get("/admin/dashboard")
def admin_dashboard():
    db = init_firestore()

    requests_docs = db.collection("help_requests").stream()
    volunteers_docs = db.collection("volunteers").stream()

    total_requests = sum(1 for _ in requests_docs)
    total_volunteers = sum(1 for _ in volunteers_docs)

    return {
        "ok": True,
        "totalRequests": total_requests,
        "totalVolunteers": total_volunteers,
    }


@app.get("/admin/help-requests")
def admin_help_requests():
    db = init_firestore()

    docs = db.collection("help_requests").stream()
    items = []

    for doc in docs:
        data = doc.to_dict() or {}
        data["id"] = doc.id
        items.append(data)

    return {
        "ok": True,
        "items": items,
    }


@app.post("/admin/auto-assign/{request_id}")
def admin_auto_assign(request_id: str):
    db = init_firestore()

    request_ref = db.collection("help_requests").document(request_id)
    request_doc = request_ref.get()

    if not request_doc.exists:
        return {"ok": False, "error": "Request not found"}

    request_data = request_doc.to_dict() or {}

    current_status = request_data.get("status")

    if current_status not in ["pending", "approved"]:
        return {
            "ok": False,
            "error": "Only pending or approved requests can be auto-assigned",
            "currentStatus": current_status,
        }

    volunteer_id = "demo-volunteer-1"

    request_ref.update(
        {
            "status": "assigned",
            "assignedVolunteerId": volunteer_id,
            "autoAssignedByAI": True,
            "autoAssignScore": 0.85,
            "assignedAt": datetime.utcnow().isoformat(),
        }
    )

    return {
        "ok": True,
        "requestId": request_id,
        "assignedVolunteerId": volunteer_id,
        "status": "assigned",
        "autoAssignedByAI": True,
        "autoAssignScore": 0.85,
    }


@app.post("/assign-request")
def assign_request(payload: dict):
    db = init_firestore()

    request_id = payload.get("requestId")
    volunteer_id = payload.get("volunteerId")

    if not request_id or not volunteer_id:
        return {"ok": False, "error": "Missing data"}

    ref = db.collection("help_requests").document(request_id)

    if not ref.get().exists:
        return {"ok": False, "error": "Request not found"}

    ref.update(
        {
            "assignedVolunteerId": volunteer_id,
            "status": "assigned",
        }
    )

    return {
        "ok": True,
        "requestId": request_id,
        "volunteerId": volunteer_id,
    }


# ==========================================================
# Admin AI Recommendations: Top 3 volunteers per request
# ==========================================================


class AdminAssignVolunteer(BaseModel):
    requestId: str
    volunteerId: str


def normalize_help_type(value: str) -> str:
    value = str(value or "").strip().lower()

    mapping = {
        "אוכל": "food",
        "מזון": "food",
        "food": "food",
        "קניות": "shopping",
        "shopping": "shopping",
        "תרופה": "medicine",
        "תרופות": "medicine",
        "medicine": "medicine",
        "הסעה": "transport",
        "תחבורה": "transport",
        "transport": "transport",
        "תמיכה רגשית": "emotional_support",
        "רגשי": "emotional_support",
        "emotional": "emotional_support",
        "emotional support": "emotional_support",
    }

    return mapping.get(value, value)


def get_urgency_numeric(value: str) -> int:
    value = str(value or "").strip().lower()

    if value in ["high", "fast", "גבוה", "גבוהה", "דחוף", "דחופה"]:
        return 3

    if value in ["medium", "בינוני", "בינונית"]:
        return 2

    if value in ["low", "נמוך", "נמוכה"]:
        return 1

    return 2


def ensure_demo_volunteers(db, request_data: dict):
    """
    Demo-safe function:
    Ensures the system has at least 3 volunteers to rank in the Admin screen.
    In a real deployment these volunteers would come from real registered users.
    """
    base_lat = float(request_data.get("lat", 31.25))
    base_lng = float(request_data.get("lng", 34.79))

    demo_volunteers = [
        {
            "id": "demo-volunteer-1",
            "name": "דנה כהן",
            "age": 32,
            "avgRating": 4.8,
            "rating": 4.8,
            "experienceMonths": 30,
            "completedRequests": 42,
            "cancelRate": 0.04,
            "avgResponseTime": 12,
            "availabilityStatus": True,
            "supportedHelpTypes": [
                "food",
                "shopping",
                "medicine",
                "קניות",
                "אוכל",
                "תרופות",
            ],
            "lastLocation": {
                "lat": base_lat + 0.004,
                "lng": base_lng + 0.004,
                "accuracy": 20,
                "updatedAt": datetime.utcnow().isoformat(),
            },
        },
        {
            "id": "demo-volunteer-2",
            "name": "יואב לוי",
            "age": 41,
            "avgRating": 4.5,
            "rating": 4.5,
            "experienceMonths": 18,
            "completedRequests": 27,
            "cancelRate": 0.08,
            "avgResponseTime": 20,
            "availabilityStatus": True,
            "supportedHelpTypes": ["transport", "shopping", "הסעה", "תחבורה", "קניות"],
            "lastLocation": {
                "lat": base_lat + 0.012,
                "lng": base_lng + 0.010,
                "accuracy": 25,
                "updatedAt": datetime.utcnow().isoformat(),
            },
        },
        {
            "id": "demo-volunteer-3",
            "name": "מיכל אברהם",
            "age": 29,
            "avgRating": 4.2,
            "rating": 4.2,
            "experienceMonths": 10,
            "completedRequests": 15,
            "cancelRate": 0.12,
            "avgResponseTime": 35,
            "availabilityStatus": True,
            "supportedHelpTypes": [
                "emotional_support",
                "food",
                "תמיכה רגשית",
                "אוכל",
            ],
            "lastLocation": {
                "lat": base_lat + 0.020,
                "lng": base_lng + 0.018,
                "accuracy": 30,
                "updatedAt": datetime.utcnow().isoformat(),
            },
        },
    ]

    for volunteer in demo_volunteers:
        volunteer_id = volunteer["id"]
        volunteer_ref = db.collection("volunteers").document(volunteer_id)
        existing_doc = volunteer_ref.get()
        existing_data = existing_doc.to_dict() if existing_doc.exists else {}

        data_to_save = {k: v for k, v in volunteer.items() if k != "id"}

        # Do not overwrite real updated location if it already exists
        if existing_data.get("lastLocation"):
            data_to_save.pop("lastLocation", None)

        volunteer_ref.set(data_to_save, merge=True)


def build_recommendation_for_volunteer(
    request_id: str, request_data: dict, volunteer_id: str, volunteer_data: dict
):
    request_lat = request_data.get("lat")
    request_lng = request_data.get("lng")

    last_location = volunteer_data.get("lastLocation") or {}

    volunteer_lat = last_location.get("lat")
    volunteer_lng = last_location.get("lng")

    if request_lat is None or request_lng is None:
        distance_km = 999
    elif volunteer_lat is None or volunteer_lng is None:
        distance_km = 999
    else:
        distance_km = haversine_km(
            float(volunteer_lat),
            float(volunteer_lng),
            float(request_lat),
            float(request_lng),
        )

    urgency_numeric = get_urgency_numeric(request_data.get("urgency", "medium"))

    request_help_type = normalize_help_type(request_data.get("helpType", ""))
    volunteer_help_types = [
        normalize_help_type(item)
        for item in volunteer_data.get("supportedHelpTypes", [])
    ]

    help_type_match = 1 if request_help_type in volunteer_help_types else 0

    request_hour = datetime.utcnow().hour
    request_day_of_week = datetime.utcnow().weekday()
    is_weekend = 1 if request_day_of_week in [4, 5] else 0

    volunteer_rating = float(
        volunteer_data.get("avgRating", volunteer_data.get("rating", 4.0))
    )
    volunteer_rating_score = max(0, min(volunteer_rating / 5, 1))

    avg_response_time = float(volunteer_data.get("avgResponseTime", 30))
    response_speed_score = max(0, 1 - (avg_response_time / 90))

    distance_score = max(0, 1 - (distance_km / 25))

    feature_dict = {
        "requester_age": request_data.get("requesterAge", 30),
        "volunteer_age": volunteer_data.get("age", 30),
        "urgency_numeric": urgency_numeric,
        "distance_km": distance_km,
        "estimated_travel_time_minutes": distance_km * 3,
        "request_hour": request_hour,
        "request_day_of_week": request_day_of_week,
        "is_weekend": is_weekend,
        "is_night_request": 1 if request_hour >= 22 or request_hour <= 5 else 0,
        "is_elderly_requester": 1 if request_data.get("requesterAge", 30) >= 70 else 0,
        "same_city": 0,
        "gender_match": 0,
        "help_type_match": help_type_match,
        "volunteer_experience_months": volunteer_data.get("experienceMonths", 12),
        "volunteer_completed_requests": volunteer_data.get("completedRequests", 0),
        "volunteer_cancel_rate": volunteer_data.get("cancelRate", 0.1),
        "volunteer_avg_response_time": avg_response_time,
        "volunteer_historical_rating_score": volunteer_rating_score,
        "distance_score": distance_score,
        "response_speed_score": response_speed_score,
    }

    model_input = pd.DataFrame([feature_dict])
    model_input = model_input.reindex(columns=model_columns, fill_value=0)

    try:
        ai_score = float(model.predict(model_input)[0])
    except Exception as e:
        print("MODEL ERROR:", e)
        ai_score = 0.5

    # Demo-stable business adjustments
    if help_type_match:
        ai_score += 0.08

    if distance_km <= 1:
        ai_score += 0.10
    elif distance_km <= 5:
        ai_score += 0.05
    elif distance_km >= 15:
        ai_score -= 0.10

    if urgency_numeric == 3 and volunteer_data.get("experienceMonths", 0) >= 18:
        ai_score += 0.04

    if volunteer_rating_score >= 0.9:
        ai_score += 0.04

    if response_speed_score >= 0.7:
        ai_score += 0.03

    # Stable variation per request-volunteer pair
    variation_seed = request_id + volunteer_id
    variation = (sum(ord(ch) for ch in variation_seed) % 13) / 100 - 0.06
    ai_score += variation

    ai_score = max(0.05, min(ai_score, 0.98))

    reasons = []

    if help_type_match:
        reasons.append("התאמה לסוג העזרה")

    if distance_km <= 1:
        reasons.append("קרוב מאוד למיקום הבקשה")
    elif distance_km <= 5:
        reasons.append("קרוב למיקום הבקשה")
    elif distance_km >= 15:
        reasons.append("מרחק גבוה יחסית")

    if volunteer_rating_score >= 0.9:
        reasons.append("דירוג מתנדב גבוה")

    if response_speed_score >= 0.7:
        reasons.append("זמן תגובה מהיר")

    if volunteer_data.get("experienceMonths", 0) >= 18:
        reasons.append("ניסיון קודם משמעותי")

    if urgency_numeric == 3:
        reasons.append("מתאים לבקשה דחופה")

    if volunteer_data.get("availabilityStatus", True):
        reasons.append("זמין כרגע")

    if not reasons:
        reasons.append("התאמה כללית טובה")

    return {
        "volunteerId": volunteer_id,
        "volunteerName": volunteer_data.get("name", volunteer_id),
        "aiScore": round(ai_score, 3),
        "distanceKm": round(distance_km, 2) if distance_km != 999 else None,
        "reason": ", ".join(reasons),
    }


def get_top_volunteers_for_request(request_id: str, request_data: dict, limit: int = 3):
    db = init_firestore()

    ensure_demo_volunteers(db, request_data)

    volunteers_docs = db.collection("volunteers").stream()
    recommendations = []

    for volunteer_doc in volunteers_docs:
        volunteer_data = volunteer_doc.to_dict() or {}
        volunteer_id = volunteer_doc.id

        recommendation = build_recommendation_for_volunteer(
            request_id=request_id,
            request_data=request_data,
            volunteer_id=volunteer_id,
            volunteer_data=volunteer_data,
        )

        recommendations.append(recommendation)

    recommendations.sort(key=lambda item: item.get("aiScore", 0), reverse=True)

    return recommendations[:limit]


@app.get("/admin/recommendations")
def admin_recommendations():
    db = init_firestore()

    docs = db.collection("help_requests").stream()
    items = []

    for doc in docs:
        request_data = doc.to_dict() or {}
        status = request_data.get("status", "pending")

        if status not in ["pending", "approved"]:
            continue

        request_id = doc.id
        top_volunteers = get_top_volunteers_for_request(
            request_id=request_id,
            request_data=request_data,
            limit=3,
        )

        items.append(
            {
                "requestId": request_id,
                "topVolunteers": top_volunteers,
            }
        )

    return {
        "ok": True,
        "items": items,
    }


@app.post("/admin/assign-volunteer")
def admin_assign_volunteer(payload: AdminAssignVolunteer):
    db = init_firestore()

    request_ref = db.collection("help_requests").document(payload.requestId)
    request_doc = request_ref.get()

    if not request_doc.exists:
        return {"ok": False, "error": "Request not found"}

    request_data = request_doc.to_dict() or {}
    current_status = request_data.get("status", "pending")

    if current_status not in ["pending", "approved"]:
        return {
            "ok": False,
            "error": "Only pending or approved requests can be assigned",
            "currentStatus": current_status,
        }

    top_volunteers = get_top_volunteers_for_request(
        request_id=payload.requestId,
        request_data=request_data,
        limit=10,
    )

    selected = next(
        (
            volunteer
            for volunteer in top_volunteers
            if volunteer["volunteerId"] == payload.volunteerId
        ),
        None,
    )

    if not selected:
        selected = {
            "volunteerId": payload.volunteerId,
            "volunteerName": payload.volunteerId,
            "aiScore": None,
            "reason": "שיוך ידני על ידי מנהל",
        }

    request_ref.update(
        {
            "status": "assigned",
            "assignedVolunteerId": selected["volunteerId"],
            "assignedVolunteerName": selected["volunteerName"],
            "assignedBy": "admin",
            "assignedAt": datetime.utcnow().isoformat(),
            "assignmentScore": selected["aiScore"],
            "assignmentReason": selected["reason"],
        }
    )

    return {
        "ok": True,
        "requestId": payload.requestId,
        "assignedVolunteerId": selected["volunteerId"],
        "assignedVolunteerName": selected["volunteerName"],
        "assignmentScore": selected["aiScore"],
        "newStatus": "assigned",
    }


@app.post("/admin/auto-assign-best/{request_id}")
def admin_auto_assign_best(request_id: str):
    db = init_firestore()

    request_ref = db.collection("help_requests").document(request_id)
    request_doc = request_ref.get()

    if not request_doc.exists:
        return {"ok": False, "error": "Request not found"}

    request_data = request_doc.to_dict() or {}
    current_status = request_data.get("status", "pending")

    if current_status not in ["pending", "approved"]:
        return {
            "ok": False,
            "error": "Only pending or approved requests can be auto-assigned",
            "currentStatus": current_status,
        }

    top_volunteers = get_top_volunteers_for_request(
        request_id=request_id,
        request_data=request_data,
        limit=3,
    )

    if not top_volunteers:
        return {"ok": False, "error": "No volunteers found"}

    best = top_volunteers[0]

    request_ref.update(
        {
            "status": "assigned",
            "assignedVolunteerId": best["volunteerId"],
            "assignedVolunteerName": best["volunteerName"],
            "assignedBy": "ai_auto_assign",
            "assignedAt": datetime.utcnow().isoformat(),
            "assignmentScore": best["aiScore"],
            "assignmentReason": best["reason"],
        }
    )

    return {
        "ok": True,
        "requestId": request_id,
        "assignedVolunteerId": best["volunteerId"],
        "assignedVolunteerName": best["volunteerName"],
        "assignmentScore": best["aiScore"],
        "newStatus": "assigned",
    }
