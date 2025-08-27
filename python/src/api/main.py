from fastapi import FastAPI, HTTPException, Depends, Security, UploadFile, File
from fastapi.security import APIKeyHeader
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime
import json

from .models import Process, ProcessDB, ProcessStep, ProcessStepDB
from .database import SessionLocal, engine, get_db
from . import optimization

app = FastAPI()
app.include_router(optimization.router)

# Create database tables
ProcessDB.metadata.create_all(bind=engine)

# API Key for authentication
API_KEY = "your-super-secret-api-key" # In a real app, use environment variables or a config file
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

def get_api_key(api_key: str = Security(api_key_header)):
    if api_key == API_KEY:
        return api_key
    raise HTTPException(status_code=403, detail="Could not validate credentials")

@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.get("/processes", response_model=List[Process])
def get_processes(db: Session = Depends(get_db)):
    processes = db.query(ProcessDB).all()
    return processes

@app.get("/processes/{process_id}", response_model=Process)
def get_process(process_id: int, db: Session = Depends(get_db)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    return process

@app.post("/processes", response_model=Process)
def create_process(process: Process, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_process = ProcessDB(**process.dict())
    db.add(db_process)
    db.commit()
    db.refresh(db_process)
    return db_process

@app.put("/processes/{process_id}", response_model=Process)
def update_process(process_id: int, updated_process: Process, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not db_process:
        raise HTTPException(status_code=404, detail="Process not found")
    for key, value in updated_process.dict().items():
        setattr(db_process, key, value)
    db.commit()
    db.refresh(db_process)
    return db_process

@app.delete("/processes/{process_id}")
def delete_process(process_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not db_process:
        raise HTTPException(status_code=404, detail="Process not found")
    db.delete(db_process)
    db.commit()
    return {"message": "Process deleted"}


# ProcessStep CRUD operations
@app.get("/processes/{process_id}/steps", response_model=List[ProcessStep])
def get_process_steps(process_id: int, db: Session = Depends(get_db)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    return process.steps

@app.get("/processes/{process_id}/steps/{step_id}", response_model=ProcessStep)
def get_process_step(process_id: int, step_id: int, db: Session = Depends(get_db)):
    step = db.query(ProcessStepDB).filter(
        ProcessStepDB.id == step_id,
        ProcessStepDB.process_id == process_id
    ).first()
    if not step:
        raise HTTPException(status_code=404, detail="Process step not found or does not belong to this process")
    return step

@app.post("/processes/{process_id}/steps", response_model=ProcessStep)
def create_process_step(process_id: int, step: ProcessStep, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    
    db_step = ProcessStepDB(**step.dict(exclude={"id"}), process_id=process_id)
    db.add(db_step)
    db.commit()
    db.refresh(db_step)
    return db_step

@app.put("/processes/{process_id}/steps/{step_id}", response_model=ProcessStep)
def update_process_step(process_id: int, step_id: int, updated_step: ProcessStep, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_step = db.query(ProcessStepDB).filter(
        ProcessStepDB.id == step_id,
        ProcessStepDB.process_id == process_id
    ).first()
    if not db_step:
        raise HTTPException(status_code=404, detail="Process step not found or does not belong to this process")
    
    for key, value in updated_step.dict(exclude={"id", "process_id"}).items():
        setattr(db_step, key, value)
    db.commit()
    db.refresh(db_step)
    return db_step

@app.delete("/processes/{process_id}/steps/{step_id}")
def delete_process_step(process_id: int, step_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_step = db.query(ProcessStepDB).filter(
        ProcessStepDB.id == step_id,
        ProcessStepDB.process_id == process_id
    ).first()
    if not db_step:
        raise HTTPException(status_code=404, detail="Process step not found or does not belong to this process")
    
    db.delete(db_step)
    db.commit()
    return {"message": "Process step deleted"}

@app.post("/discover/process", response_model=Process)
def discover_process(process_name: str, process_description: str, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    # Simulate AI/ML discovery by creating a new process with default values
    new_process = Process(
        id=0, # ID will be assigned by the database
        name=process_name,
        description=process_description,
        owner="Discovered AI",
        stakeholders=[],
        version="1.0",
        last_updated=datetime.now(),
        manual_steps=0,
        automated_steps=0
    )
    db_process = ProcessDB(**new_process.dict())
    db.add(db_process)
    db.commit()
    db.refresh(db_process)
    return db_process

@app.post("/discover/process-from-events", response_model=Process)
def discover_process_from_raw_events(raw_events: List[Dict[str, Any]], db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    # Use the process mining module to discover the process
    discovered_process_pydantic = discover_process_from_events(raw_events)

    # Create the ProcessDB entry
    db_process = ProcessDB(**discovered_process_pydantic.dict(exclude={"id", "steps"}))
    db.add(db_process)
    db.commit()
    db.refresh(db_process)

    # Create ProcessStepDB entries
    if hasattr(discovered_process_pydantic, 'steps') and discovered_process_pydantic.steps:
        for step_pydantic in discovered_process_pydantic.steps:
            db_step = ProcessStepDB(**step_pydantic.dict(exclude={"id"}), process_id=db_process.id)
            db.add(db_step)
            db.commit()
            db.refresh(db_step)
    
    # Refresh the process to include its newly created steps for the response
    db.refresh(db_process)
    return db_process

@app.get("/processes/{process_id}/documentation")
def get_process_documentation(process_id: int, db: Session = Depends(get_db)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    
    # Ensure steps are loaded
    db.refresh(process) # This should load the steps relationship
    
    documentation = generate_process_documentation(process, process.steps)
    return {"process_id": process_id, "documentation": documentation}

@app.post("/metrics/record", response_model=ProcessMetric)
def record_process_metric(metric: ProcessMetric, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    # Validate process_id and step_id if provided
    if metric.process_id:
        process = db.query(ProcessDB).filter(ProcessDB.id == metric.process_id).first()
        if not process:
            raise HTTPException(status_code=404, detail="Process not found for this metric.")
    if metric.step_id:
        step = db.query(ProcessStepDB).filter(ProcessStepDB.id == metric.step_id).first()
        if not step:
            raise HTTPException(status_code=404, detail="Process step not found for this metric.")

    db_metric = ProcessMetricDB(**metric.dict())
    db.add(db_metric)
    db.commit()
    db.refresh(db_metric)
    return db_metric

@app.get("/processes/{process_id}/metrics", response_model=List[ProcessMetric])
def get_process_metrics(process_id: int, db: Session = Depends(get_db)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    
    metrics = db.query(ProcessMetricDB).filter(
        (ProcessMetricDB.process_id == process_id) | 
        (ProcessMetricDB.step_id.in_([step.id for step in process.steps]))
    ).all()
    
    return metrics

@app.get("/processes/{process_id}/predict-outcome")
def get_process_prediction(process_id: int, db: Session = Depends(get_db)):
    # Check if process exists
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    
    prediction = predict_process_outcome(process_id)
    return prediction

@app.post("/processes/{process_id}/trigger-rpa")
def trigger_rpa_process(process_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    
    # Simulate interaction with an external RPA platform
    print(f"Simulating RPA trigger for Process ID: {process_id}")
    # In a real scenario, this would involve calling an RPA platform's API
    
    return {"message": f"RPA trigger simulated for process {process_id}", "status": "triggered"}

@app.get("/process-templates")
def get_process_templates():
    # Simulate a list of process templates from a marketplace
    templates = [
        {"id": "template-001", "name": "Employee Onboarding", "description": "Standard process for new employee onboarding.", "category": "HR"},
        {"id": "template-002", "name": "Invoice Processing", "description": "Automated invoice processing workflow.", "category": "Finance"},
        {"id": "template-003", "name": "Customer Support Ticket Resolution", "description": "Workflow for resolving customer support tickets.", "category": "Customer Service"}
    ]
    return templates

@app.get("/processes/{process_id}/compliance-check")
def get_process_compliance(process_id: int, db: Session = Depends(get_db)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    
    # Simulate a compliance check
    compliance_status = "Compliant" if process_id % 2 == 0 else "Non-Compliant - Requires Review"
    issues = []
    if compliance_status == "Non-Compliant - Requires Review":
        issues.append("Missing audit trail for critical steps.")
        issues.append("Data privacy concerns in step 3.")

    return {"process_id": process_id, "status": compliance_status, "issues": issues}



from .models import RawEvent, RawEventDB, ProcessMetric, ProcessMetricDB # Add RawEvent and RawEventDB import
from .ml.process_mining import discover_process_from_events
from .ml.nlp_documentation import generate_process_documentation
from .ml.prediction_model import predict_process_outcome

@app.post("/ingest/event")
def ingest_event(event: RawEvent, db: Session = Depends(get_db)):
    db_event = RawEventDB(**event.dict())
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return {"status": "Event received and stored", "event_id": db_event.id}

@app.post("/upload-process-data")
async def upload_process_data(file: UploadFile = File(...), db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    if not file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="Only JSON files are accepted.")

    content = await file.read()
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format.")

    if not isinstance(data, list):
        raise HTTPException(status_code=400, detail="JSON must be a list of processes.")

    created_processes = []
    for process_data in data:
        try:
            # Create Process
            process_model = Process(**{k: v for k, v in process_data.items() if k != "steps"})
            db_process = ProcessDB(**process_model.dict(exclude={"id"}))
            db.add(db_process)
            db.commit()
            db.refresh(db_process)
            
            # Create Process Steps
            if "steps" in process_data and isinstance(process_data["steps"], list):
                for step_data in process_data["steps"]:
                    step_model = ProcessStep(**{k: v for k, v in step_data.items() if k != "id"}, process_id=db_process.id)
                    db_step = ProcessStepDB(**step_model.dict(exclude={"id"}))
                    db.add(db_step)
                    db.commit()
                    db.refresh(db_step)
            created_processes.append(db_process.id)
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Error processing data: {e}")

    return {"message": f"Successfully uploaded and processed {len(created_processes)} processes.", "process_ids": created_processes}
