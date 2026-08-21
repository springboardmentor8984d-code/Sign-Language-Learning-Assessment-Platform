import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.models.user import User, UserRole
from app.utils.security import get_password_hash

# Use in-memory SQLite for instantaneous local test execution
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_sllap.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_user_registration_and_login():
    # Register Learner
    reg_res = client.post("/api/v1/auth/register", json={
        "email": "testlearner@sllap.edu",
        "password": "Password123!",
        "full_name": "Test Learner",
        "role": "Learner"
    })
    assert reg_res.status_code == 200
    data = reg_res.json()
    assert "access_token" in data
    assert data["user"]["email"] == "testlearner@sllap.edu"

    # Login
    login_res = client.post("/api/v1/auth/login", json={
        "email": "testlearner@sllap.edu",
        "password": "Password123!"
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    assert len(token) > 20

def test_ai_gesture_evaluation_and_feedback():
    # Evaluate frame with mock landmarks
    mock_landmarks = [{"x": 0.5, "y": 0.5, "z": 0.0} for _ in range(21)]
    # Modify fingertips for Sign A
    mock_landmarks[4] = {"x": 0.6, "y": 0.4, "z": 0.0}
    
    res = client.post("/api/v1/practice/evaluate-frame", json={
        "sign_id": 1,
        "landmarks": mock_landmarks
    })
    assert res.status_code == 200
    eval_data = res.json()
    assert "metrics" in eval_data
    assert "hand_shape_accuracy" in eval_data["metrics"]
    assert "feedback" in eval_data
    assert len(eval_data["feedback"]) > 0
