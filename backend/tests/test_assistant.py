import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_and_welcome():
    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json() == {"status": "healthy", "assistant": "YVI Assistant"}

    welcome_res = client.get("/api/welcome")
    assert welcome_res.status_code == 200
    data = welcome_res.json()
    assert data["session_id"] == "welcome"
    assert isinstance(data["reply"], str) and len(data["reply"]) > 0
    assert isinstance(data["quick_replies"], list) and len(data["quick_replies"]) > 0

    logs_res = client.get("/api/logs")
    assert logs_res.status_code == 404


def test_security_incident_escalation():
    session_id = f"test_sec_{uuid.uuid4().hex[:8]}"
    res = client.post(
        "/api/chat",
        json={
            "session_id": session_id,
            "message": "Urgent! We have a ransomware cyber attack and data breach!",
        },
    )
    assert res.status_code == 200
    reply = res.json()["reply"]
    assert "+91-9014986761" in reply
    assert "+971-566381490" in reply
    assert "info@yvitech.com" in reply


def test_off_topic_guardrail():
    session_id = f"test_off_{uuid.uuid4().hex[:8]}"
    res = client.post(
        "/api/chat",
        json={
            "session_id": session_id,
            "message": "Who won the cricket world cup match yesterday?",
        },
    )
    assert res.status_code == 200
    reply = res.json()["reply"]
    assert "YVI Technologies" in reply


def test_grounded_rag_qa():
    session_id = f"test_rag_{uuid.uuid4().hex[:8]}"
    res = client.post(
        "/api/chat",
        json={
            "session_id": session_id,
            "message": "Who is the founder of YVI Technologies and where are your offices located?",
        },
    )
    assert res.status_code == 200
    reply = res.json()["reply"]
    assert "Ramgopal Yarra" in reply
    assert "Hyderabad" in reply
    assert "Dubai" in reply


def test_lead_capture_five_step_uae_routing():
    session_id = f"test_lead_{uuid.uuid4().hex[:8]}"

    r1 = client.post("/api/chat", json={"session_id": session_id, "message": "I would like to talk to sales"})
    assert r1.status_code == 200
    assert "name" in r1.json()["reply"].lower()

    r2 = client.post("/api/chat", json={"session_id": session_id, "message": "Amina Al Mansoor"})
    assert r2.status_code == 200
    assert "company" in r2.json()["reply"].lower()

    r3 = client.post("/api/chat", json={"session_id": session_id, "message": "Gulf Tech LLC"})
    assert r3.status_code == 200
    assert "email" in r3.json()["reply"].lower() or "phone" in r3.json()["reply"].lower()

    r4 = client.post("/api/chat", json={"session_id": session_id, "message": "amina@gulftech.ae"})
    assert r4.status_code == 200
    assert "country" in r4.json()["reply"].lower()

    r5 = client.post("/api/chat", json={"session_id": session_id, "message": "UAE"})
    assert r5.status_code == 200
    assert "help with" in r5.json()["reply"].lower()

    r6 = client.post("/api/chat", json={"session_id": session_id, "message": "Cloud ERP implementation"})
    assert r6.status_code == 200
    reply = r6.json()["reply"]
    assert "Dubai Team" in reply
    assert "Amina Al Mansoor" in reply
    assert "amina@gulftech.ae" in reply
