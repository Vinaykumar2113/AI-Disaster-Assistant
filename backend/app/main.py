import uuid
from contextlib import asynccontextmanager
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import config, guidance
from .db import Alert, Base, Photo, Report, SessionLocal, Shelter, User, engine, get_db
from .photos import MAX_BYTES, clean_photo
from .ratelimit import check_login_allowed, clear_failures, record_failure
from .schemas import (
    AlertIn, AlertOut, Answer, Question, Register, ReportIn, ReportOut, RoleUpdate, ShelterIn,
    ShelterOut, StatusUpdate, Token, UserOut,
)
from .security import create_token, current_user, hash_password, require_role, verify_password

staff = require_role("officer", "admin")
admin = require_role("admin")
NEXT_STATUS = {"reported": "accepted", "accepted": "in_progress", "in_progress": "resolved"}


def create_first_admin() -> None:
    if not (config.ADMIN_EMAIL and config.ADMIN_PASSWORD):
        return
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == config.ADMIN_EMAIL)) is None:
            db.add(User(full_name="Administrator", email=config.ADMIN_EMAIL, role="admin",
                        password_hash=hash_password(config.ADMIN_PASSWORD)))
            db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    create_first_admin()
    yield


app = FastAPI(title="AI Disaster Response Assistant", version="1.0.0", lifespan=lifespan)
api = APIRouter(prefix="/api")


def find(db: Session, model, item_id: uuid.UUID):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return item


@api.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


# --- Accounts ---


@api.post("/register", response_model=Token, status_code=201, tags=["Accounts"])
def register(body: Register, db: Session = Depends(get_db)):
    user = User(**body.model_dump(exclude={"password"}), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "That email is already registered")
    return Token(access_token=create_token(user.id))


@api.post("/login", response_model=Token, tags=["Accounts"])
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    ip, email = request.client.host if request.client else "", form.username.lower()
    check_login_allowed(ip, email)
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(form.password, user.password_hash):
        record_failure(ip, email)
        raise HTTPException(401, "Wrong email or password")
    clear_failures(ip, email)
    return Token(access_token=create_token(user.id))


@api.get("/profile", response_model=UserOut, tags=["Accounts"])
def profile(user: User = Depends(current_user)):
    return user


@api.get("/users", response_model=list[UserOut], tags=["Admin"])
def list_users(_: User = Depends(admin), db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.created_at)).all()


@api.put("/users/{user_id}", response_model=UserOut, tags=["Admin"])
def change_role(user_id: uuid.UUID, body: RoleUpdate, me: User = Depends(admin), db: Session = Depends(get_db)):
    if user_id == me.id:
        raise HTTPException(409, "You cannot change your own role")
    user = find(db, User, user_id)
    user.role = body.role
    db.commit()
    return user


# --- Disaster reports ---


@api.post("/reports", response_model=ReportOut, status_code=201, tags=["Reports"])
def create_report(body: ReportIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    report = Report(**body.model_dump(), user_id=user.id)
    db.add(report)
    db.commit()
    return report


@api.get("/reports", response_model=list[ReportOut], tags=["Reports"])
def list_reports(
    skip: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=100),
    user: User = Depends(current_user), db: Session = Depends(get_db),
):
    """Citizens see their own reports. Officers and admins see all of them."""
    query = select(Report).order_by(Report.created_at.desc()).offset(skip).limit(limit)
    if user.role == "citizen":
        query = query.where(Report.user_id == user.id)
    return db.scalars(query).all()


def visible_report(report_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    report = find(db, Report, report_id)
    if user.role == "citizen" and report.user_id != user.id:
        raise HTTPException(404, "Report not found")
    return report


@api.get("/reports/{report_id}", response_model=ReportOut, tags=["Reports"])
def get_report(report: Report = Depends(visible_report)):
    return report


@api.put("/reports/{report_id}/status", response_model=ReportOut, tags=["Reports"])
def update_status(
    report_id: uuid.UUID, body: StatusUpdate, user: User = Depends(staff), db: Session = Depends(get_db)
):
    """Move a report one step on: reported, accepted, in progress, resolved."""
    # The row lock stops two officers accepting the same report (PostgreSQL; SQLite ignores it).
    report = db.scalar(select(Report).where(Report.id == report_id).with_for_update())
    if report is None:
        raise HTTPException(404, "Report not found")
    if NEXT_STATUS.get(report.status) != body.status:
        raise HTTPException(409, f"This report is already {report.status.replace('_', ' ')}")
    if body.status == "accepted":
        report.officer_id = user.id
    elif user.role != "admin" and report.officer_id != user.id:
        raise HTTPException(403, "Another officer is handling this report")
    report.status = body.status
    db.commit()
    return report


@api.delete("/reports/{report_id}", status_code=204, tags=["Reports"])
def delete_report(
    report: Report = Depends(visible_report), user: User = Depends(current_user), db: Session = Depends(get_db)
):
    if user.role != "admin" and (report.user_id != user.id or report.status != "reported"):
        raise HTTPException(403, "Only your own reports can be deleted, and only before they are accepted")
    if photo := db.get(Photo, report.id):
        db.delete(photo)
        db.flush()
    db.delete(report)
    db.commit()


@api.put("/reports/{report_id}/photo", response_model=ReportOut, tags=["Reports"])
def add_photo(
    file: UploadFile, report: Report = Depends(visible_report),
    user: User = Depends(current_user), db: Session = Depends(get_db),
):
    if report.user_id != user.id:
        raise HTTPException(403, "Only the person who sent a report can add its photo")
    data = clean_photo(file.file.read(MAX_BYTES + 1))
    db.merge(Photo(report_id=report.id, data=data))
    report.has_photo = True
    db.commit()
    return report


@api.get("/reports/{report_id}/photo", tags=["Reports"])
def get_photo(report: Report = Depends(visible_report), db: Session = Depends(get_db)):
    photo = db.get(Photo, report.id)
    if photo is None:
        raise HTTPException(404, "This report has no photo")
    return Response(photo.data, media_type="image/jpeg", headers={"Cache-Control": "private"})


# --- Shelters ---


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Straight-line distance (haversine)."""
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * asin(sqrt(min(1, a)))


@api.get("/shelters", response_model=list[ShelterOut], tags=["Shelters"])
def list_shelters(db: Session = Depends(get_db)):
    return db.scalars(select(Shelter).order_by(Shelter.shelter_name)).all()


@api.get("/shelters/nearby", response_model=list[ShelterOut], tags=["Shelters"])
def nearby_shelters(
    latitude: float = Query(ge=-90, le=90), longitude: float = Query(ge=-180, le=180),
    limit: int = Query(5, ge=1, le=50), db: Session = Depends(get_db),
):
    """The closest shelters that still have space."""
    shelters = [
        ShelterOut.model_validate(s).model_copy(
            update={"distance_km": round(distance_km(latitude, longitude, s.latitude, s.longitude), 1)}
        )
        for s in db.scalars(select(Shelter).where(Shelter.available_capacity > 0))
    ]
    return sorted(shelters, key=lambda s: s.distance_km)[:limit]


@api.post("/shelters", response_model=ShelterOut, status_code=201, tags=["Shelters"])
def create_shelter(body: ShelterIn, _: User = Depends(admin), db: Session = Depends(get_db)):
    shelter = Shelter(**body.model_dump())
    db.add(shelter)
    db.commit()
    return shelter


@api.put("/shelters/{shelter_id}", response_model=ShelterOut, tags=["Shelters"])
def update_shelter(shelter_id: uuid.UUID, body: ShelterIn, _: User = Depends(staff), db: Session = Depends(get_db)):
    shelter = find(db, Shelter, shelter_id)
    for field, value in body.model_dump().items():
        setattr(shelter, field, value)
    db.commit()
    return shelter


@api.delete("/shelters/{shelter_id}", status_code=204, tags=["Shelters"])
def delete_shelter(shelter_id: uuid.UUID, _: User = Depends(admin), db: Session = Depends(get_db)):
    db.delete(find(db, Shelter, shelter_id))
    db.commit()


# --- Alerts, assistant and analytics ---


@api.get("/notifications", response_model=list[AlertOut], tags=["Alerts"])
def list_alerts(db: Session = Depends(get_db)):
    return db.scalars(select(Alert).order_by(Alert.created_at.desc()).limit(50)).all()


@api.post("/notifications", response_model=AlertOut, status_code=201, tags=["Alerts"])
def send_alert(body: AlertIn, user: User = Depends(staff), db: Session = Depends(get_db)):
    alert = Alert(**body.model_dump(), created_by=user.id)
    db.add(alert)
    db.commit()
    return alert


@api.post("/ai/chat", response_model=Answer, tags=["Assistant"])
def chat(body: Question, _: User = Depends(current_user)):
    text, source = guidance.answer(body.message)
    return Answer(answer=text, source=source)


@api.get("/analytics", tags=["Admin"])
def analytics(_: User = Depends(staff), db: Session = Depends(get_db)):
    def counts(column):
        return {value: count for value, count in db.execute(select(column, func.count()).group_by(column))}

    return {
        "by_status": counts(Report.status),
        "by_type": counts(Report.disaster_type),
        "by_severity": counts(Report.severity),
        "free_shelter_places": db.scalar(select(func.coalesce(func.sum(Shelter.available_capacity), 0))),
    }


app.include_router(api)

# In Docker the built frontend is served by the API, so the app has one address.
static = (Path(__file__).parent.parent / "static").resolve()
if static.is_dir():

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        file = (static / path).resolve()
        # Page addresses such as /dashboard are handled by the React router.
        return FileResponse(file if file.is_file() and file.is_relative_to(static) else static / "index.html")
