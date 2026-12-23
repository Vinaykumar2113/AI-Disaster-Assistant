import io

import pytest
from PIL import Image

from app.guidance import EMERGENCY, rule_answer
from app.main import distance_km

REPORT = {
    "disaster_type": "flood", "description": "Water entering ground floor homes",
    "severity": "high", "latitude": 13.08, "longitude": 80.27,
}
SHELTER = {
    "shelter_name": "Town Hall", "address": "Main Road", "latitude": 13.1, "longitude": 80.3,
    "capacity": 100, "available_capacity": 40,
}


def test_sign_up_cannot_choose_a_role(client):
    body = {"full_name": "Eve", "email": "eve@example.com", "password": "correct-horse", "role": "admin"}
    token = client.post("/api/register", json=body).json()["access_token"]
    assert client.get("/api/profile", headers={"Authorization": f"Bearer {token}"}).json()["role"] == "citizen"


def test_login_rules(client, citizen):
    citizen("asha")
    assert client.get("/api/reports").status_code == 401
    assert client.post("/api/login", data={"username": "asha@example.com", "password": "wrong"}).status_code == 401
    body = {"full_name": "A", "email": "ASHA@example.com", "password": "correct-horse"}
    assert client.post("/api/register", json=body).status_code == 409


def test_citizens_see_only_their_own_reports(client, citizen, officer):
    asha, ravi, meena = citizen("asha"), citizen("ravi"), officer("meena")
    report = client.post("/api/reports", headers=asha, json=REPORT).json()
    url = f"/api/reports/{report['id']}"
    assert client.get("/api/reports", headers=ravi).json() == []
    assert client.get(url, headers=ravi).status_code == 404
    assert client.delete(url, headers=ravi).status_code == 404
    assert len(client.get("/api/reports", headers=meena).json()) == 1


def test_report_moves_through_its_steps(client, citizen, officer):
    asha, meena, john = citizen("asha"), officer("meena"), officer("john")
    report_id = client.post("/api/reports", headers=asha, json=REPORT).json()["id"]

    def move(who, status):
        return client.put(f"/api/reports/{report_id}/status", headers=who, json={"status": status}).status_code

    assert move(asha, "accepted") == 403
    assert move(meena, "resolved") == 409
    assert move(meena, "accepted") == 200
    assert move(john, "accepted") == 409
    assert move(john, "in_progress") == 403
    assert client.delete(f"/api/reports/{report_id}", headers=asha).status_code == 403
    assert move(meena, "in_progress") == 200
    assert move(meena, "resolved") == 200


@pytest.mark.parametrize("change", [{"latitude": 91}, {"severity": "huge"}, {"description": "x"}])
def test_bad_reports_are_refused(client, citizen, change):
    assert client.post("/api/reports", headers=citizen("asha"), json=REPORT | change).status_code == 422


def test_nearby_shelters_are_sorted_and_have_space(client, admin):
    for change in (
        {"shelter_name": "Far", "latitude": 14.0},
        {"shelter_name": "Near"},
        {"shelter_name": "Full", "latitude": 13.08, "available_capacity": 0},
    ):
        assert client.post("/api/shelters", headers=admin, json=SHELTER | change).status_code == 201
    found = client.get("/api/shelters/nearby", params={"latitude": 13.08, "longitude": 80.27}).json()
    assert [s["shelter_name"] for s in found] == ["Near", "Far"]
    assert found[0]["distance_km"] < 5


def test_shelter_rules(client, admin, citizen):
    assert client.post("/api/shelters", headers=citizen("asha"), json=SHELTER).status_code == 403
    assert client.post("/api/shelters", headers=admin, json=SHELTER | {"available_capacity": 101}).status_code == 422


def test_only_staff_send_alerts(client, citizen, officer):
    alert = {"title": "Cyclone warning", "message": "Stay indoors"}
    assert client.post("/api/notifications", headers=citizen("asha"), json=alert).status_code == 403
    assert client.post("/api/notifications", headers=officer("meena"), json=alert).status_code == 201
    assert client.get("/api/notifications").json()[0]["title"] == "Cyclone warning"


def test_admin_rules(client, admin, citizen):
    asha = citizen("asha")
    assert client.get("/api/users", headers=asha).status_code == 403
    assert client.get("/api/analytics", headers=asha).status_code == 403
    me = client.get("/api/profile", headers=admin).json()["id"]
    assert client.put(f"/api/users/{me}", headers=admin, json={"role": "citizen"}).status_code == 409


def test_analytics_counts(client, admin, citizen):
    client.post("/api/reports", headers=citizen("asha"), json=REPORT)
    client.post("/api/shelters", headers=admin, json=SHELTER)
    body = client.get("/api/analytics", headers=admin).json()
    assert body["by_status"] == {"reported": 1} and body["free_shelter_places"] == 40


def test_assistant(client, citizen):
    body = client.post("/api/ai/chat", headers=citizen("asha"), json={"message": "There is a FLOOD here"}).json()
    assert body["source"] == "rules"
    assert body["answer"].startswith(EMERGENCY) and "higher ground" in body["answer"]
    assert "type of emergency" in rule_answer("hello")


def test_repeated_wrong_logins_are_blocked(client, citizen):
    citizen("asha")
    wrong = {"username": "asha@example.com", "password": "wrong"}
    assert [client.post("/api/login", data=wrong).status_code for _ in range(6)] == [401] * 5 + [429]
    assert client.post("/api/login", data=wrong | {"password": "correct-horse"}).status_code == 429
    citizen("ravi")
    ravi = {"username": "ravi@example.com", "password": "correct-horse"}
    assert client.post("/api/login", data=ravi).status_code == 200


def test_photos_are_private_and_lose_their_location(client, citizen, officer):
    asha, ravi, meena = citizen("asha"), citizen("ravi"), officer("meena")
    url = f"/api/reports/{client.post('/api/reports', headers=asha, json=REPORT).json()['id']}"
    image, exif = Image.new("RGB", (3000, 1000), "red"), Image.Exif()
    exif.get_ifd(0x8825)[1] = "N"  # GPS block
    exif[0x010E] = "secret note"
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    files = {"file": ("photo.jpg", buffer.getvalue())}

    assert client.put(f"{url}/photo", headers=ravi, files=files).status_code == 404
    assert client.put(f"{url}/photo", headers=meena, files=files).status_code == 403
    assert client.put(f"{url}/photo", headers=asha, files=files).json()["has_photo"] is True
    assert client.get(f"{url}/photo", headers=ravi).status_code == 404
    saved = Image.open(io.BytesIO(client.get(f"{url}/photo", headers=meena).content))
    assert saved.size == (1600, 533) and not saved.getexif()

    assert client.put(f"{url}/photo", headers=asha, files={"file": ("x.jpg", b"nope")}).status_code == 422
    assert client.delete(url, headers=asha).status_code == 204


def test_distance():
    assert distance_km(13.0827, 80.2707, 12.9716, 77.5946) == pytest.approx(290, abs=3)
