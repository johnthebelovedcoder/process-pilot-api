from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..src.api.main import app, get_db
from ..src.api.database import Base

# Setup test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"Hello": "World"}

# Add a test for creating a process
def test_create_process():
    process_data = {
        "name": "Test Process",
        "description": "A process for testing",
        "owner": "Test User",
        "stakeholders": ["Stakeholder 1", "Stakeholder 2"],
        "version": "1.0",
        "last_updated": "2025-01-01T12:00:00"
    }
    headers = {"X-API-Key": "your-super-secret-api-key"}
    response = client.post("/processes", json=process_data, headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Test Process"
    assert "id" in response.json()

# Add a test for getting processes
def test_get_processes():
    headers = {"X-API-Key": "your-super-secret-api-key"}
    response = client.get("/processes", headers=headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) > 0

# Add a test for getting a single process
def test_get_process():
    # First, create a process to retrieve
    process_data = {
        "name": "Another Test Process",
        "description": "Another process for testing",
        "owner": "Test User",
        "stakeholders": ["Stakeholder 3"],
        "version": "1.0",
        "last_updated": "2025-01-02T12:00:00"
    }
    headers = {"X-API-Key": "your-super-secret-api-key"}
    create_response = client.post("/processes", json=process_data, headers=headers)
    process_id = create_response.json()["id"]

    response = client.get(f"/processes/{process_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Another Test Process"

# Add a test for updating a process
def test_update_process():
    # First, create a process to update
    process_data = {
        "name": "Process to Update",
        "description": "This process will be updated",
        "owner": "Original Owner",
        "stakeholders": [],
        "version": "1.0",
        "last_updated": "2025-01-03T12:00:00"
    }
    headers = {"X-API-Key": "your-super-secret-api-key"}
    create_response = client.post("/processes", json=process_data, headers=headers)
    process_id = create_response.json()["id"]

    updated_data = {
        "name": "Updated Process Name",
        "owner": "New Owner"
    }
    response = client.put(f"/processes/{process_id}", json=updated_data, headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Process Name"
    assert response.json()["owner"] == "New Owner"

# Add a test for deleting a process
def test_delete_process():
    # First, create a process to delete
    process_data = {
        "name": "Process to Delete",
        "description": "This process will be deleted",
        "owner": "Delete User",
        "stakeholders": [],
        "version": "1.0",
        "last_updated": "2025-01-04T12:00:00"
    }
    headers = {"X-API-Key": "your-super-secret-api-key"}
    create_response = client.post("/processes", json=process_data, headers=headers)
    process_id = create_response.json()["id"]

    response = client.delete(f"/processes/{process_id}", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"message": "Process deleted"}

    # Verify it's actually deleted
    get_response = client.get(f"/processes/{process_id}", headers=headers)
    assert get_response.status_code == 404
