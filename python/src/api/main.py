from fastapi import FastAPI, HTTPException, Depends, Security, UploadFile, File, status
from fastapi.security import APIKeyHeader, OAuth2PasswordBearer, OAuth2PasswordRequestForm
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json
import os
import logging

from passlib.context import CryptContext
from jose import JWTError, jwt

from .models import Process, ProcessDB, ProcessStep, ProcessStepDB, RawEvent, RawEventDB, ProcessMetric, ProcessMetricDB, User, UserDB, UserInDB
from .database import SessionLocal, engine, get_db
from . import optimization

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI()
app.include_router(optimization.router)

# Create database tables
ProcessDB.metadata.create_all(bind=engine)
UserDB.metadata.create_all(bind=engine) # Create User table

# API Key for authentication
API_KEY = os.getenv("API_KEY", "your-super-secret-api-key") # Use environment variable, fallback to default for development
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

# OAuth2 and JWT settings
SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-jwt-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_user(db: Session, username: str):
    return db.query(UserDB).filter(UserDB.username == username).first()

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user(db, username=username)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: User = Depends(get_current_user)):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def get_api_key(api_key: str = Security(api_key_header)):
    if api_key == API_KEY:
        return api_key
    raise HTTPException(status_code=403, detail="Could not validate credentials")

@app.post("/users/", response_model=User)
async def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = get_user(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    hashed_password = get_password_hash(user.password)
    db_user = UserDB(username=user.username, email=user.email, full_name=user.full_name, hashed_password=hashed_password, disabled=user.disabled)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = get_user(db, username=form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me/", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user

@app.get("/")
def read_root():
    logger.info("Root endpoint accessed.")
    return {"Hello": "World"}

@app.get("/processes", response_model=List[Process])
def get_processes(db: Session = Depends(get_db)):
    processes = db.query(ProcessDB).all()
    return processes

@app.get("/processes/{process_id}", response_model=Process)
def get_process(process_id: int, db: Session = Depends(get_db)):
    try:
        process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
        if not process:
            logger.warning(f"Process with ID {process_id} not found.")
            raise HTTPException(status_code=404, detail="Process not found")
        logger.info(f"Retrieved process with ID: {process_id}")
        return process
    except Exception as e:
        logger.error(f"Error retrieving process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/processes", response_model=Process)
def create_process(process: Process, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    try:
        db_process = ProcessDB(**process.dict(exclude_unset=True))
        db.add(db_process)
        db.commit()
        db.refresh(db_process)
        logger.info(f"Process created: {db_process.name} (ID: {db_process.id})")
        return db_process
    except Exception as e:
        logger.error(f"Error creating process: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.put("/processes/{process_id}", response_model=Process)
def update_process(process_id: int, updated_process: Process, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not db_process:
        logger.warning(f"Attempted to update non-existent process with ID: {process_id}")
        raise HTTPException(status_code=404, detail="Process not found")
    try:
        for key, value in updated_process.dict(exclude_unset=True).items():
            setattr(db_process, key, value)
        db.commit()
        db.refresh(db_process)
        logger.info(f"Process updated: {db_process.name} (ID: {db_process.id})")
        return db_process
    except Exception as e:
        logger.error(f"Error updating process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.delete("/processes/{process_id}")
def delete_process(process_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not db_process:
        logger.warning(f"Attempted to delete non-existent process with ID: {process_id}")
        raise HTTPException(status_code=404, detail="Process not found")
    try:
        db.delete(db_process)
        db.commit()
        logger.info(f"Process deleted: {process_id}")
        return {"message": "Process deleted"}
    except Exception as e:
        logger.error(f"Error deleting process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")


# ProcessStep CRUD operations
@app.get("/processes/{process_id}/steps", response_model=List[ProcessStep])
def get_process_steps(process_id: int, db: Session = Depends(get_db)):
    try:
        process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
        if not process:
            logger.warning(f"Process with ID {process_id} not found when getting steps.")
            raise HTTPException(status_code=404, detail="Process not found")
        logger.info(f"Retrieved steps for process ID: {process_id}")
        return process.steps
    except Exception as e:
        logger.error(f"Error retrieving steps for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/processes/{process_id}/steps/{step_id}", response_model=ProcessStep)
def get_process_step(process_id: int, step_id: int, db: Session = Depends(get_db)):
    try:
        step = db.query(ProcessStepDB).filter(
            ProcessStepDB.id == step_id,
            ProcessStepDB.process_id == process_id
        ).first()
        if not step:
            logger.warning(f"Process step with ID {step_id} not found for process ID {process_id}.")
            raise HTTPException(status_code=404, detail="Process step not found or does not belong to this process")
        logger.info(f"Retrieved step {step_id} for process ID: {process_id}")
        return step
    except Exception as e:
        logger.error(f"Error retrieving step {step_id} for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/processes/{process_id}/steps", response_model=ProcessStep)
def create_process_step(process_id: int, step: ProcessStep, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        logger.warning(f"Process with ID {process_id} not found when creating step.")
        raise HTTPException(status_code=404, detail="Process not found")
    
    try:
        db_step = ProcessStepDB(**step.dict(exclude_unset=True), process_id=process_id)
        db.add(db_step)
        db.commit()
        db.refresh(db_step)
        logger.info(f"Process step created for process ID {process_id}: {db_step.description} (ID: {db_step.id})")
        return db_step
    except Exception as e:
        logger.error(f"Error creating process step for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.put("/processes/{process_id}/steps/{step_id}", response_model=ProcessStep)
def update_process_step(process_id: int, step_id: int, updated_step: ProcessStep, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_step = db.query(ProcessStepDB).filter(
        ProcessStepDB.id == step_id,
        ProcessStepDB.process_id == process_id
    ).first()
    if not db_step:
        logger.warning(f"Attempted to update non-existent step {step_id} for process ID {process_id}.")
        raise HTTPException(status_code=404, detail="Process step not found or does not belong to this process")
    
    try:
        for key, value in updated_step.dict(exclude_unset=True).items():
            setattr(db_step, key, value)
        db.commit()
        db.refresh(db_step)
        logger.info(f"Process step updated: {db_step.description} (ID: {db_step.id}) for process ID: {process_id}")
        return db_step
    except Exception as e:
        logger.error(f"Error updating step {step_id} for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.delete("/processes/{process_id}/steps/{step_id}")
def delete_process_step(process_id: int, step_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    db_step = db.query(ProcessStepDB).filter(
        ProcessStepDB.id == step_id,
        ProcessStepDB.process_id == process_id
    ).first()
    if not db_step:
        logger.warning(f"Attempted to delete non-existent step {step_id} for process ID {process_id}.")
        raise HTTPException(status_code=404, detail="Process step not found or does not belong to this process")
    
    try:
        db.delete(db_step)
        db.commit()
        logger.info(f"Process step deleted: {step_id} for process ID: {process_id}")
        return {"message": "Process step deleted"}
    except Exception as e:
        logger.error(f"Error deleting step {step_id} for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/discover/process", response_model=Process)
def discover_process(process_name: str, process_description: str, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    try:
        # Simulate AI/ML discovery by creating a new process with default values
        new_process = Process(
            name=process_name,
            description=process_description,
            owner="Discovered AI",
            stakeholders=[],
            version="1.0",
            last_updated=datetime.now(),
            manual_steps=0,
            automated_steps=0
        )
        db_process = ProcessDB(**new_process.dict(exclude_unset=True))
        db.add(db_process)
        db.commit()
        db.refresh(db_process)
        logger.info(f"Discovered and created process: {db_process.name} (ID: {db_process.id})")
        return db_process
    except Exception as e:
        logger.error(f"Error discovering process: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/discover/process-from-events", response_model=Process)
def discover_process_from_raw_events(raw_events: List[Dict[str, Any]], db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    try:
        # Use the process mining module to discover the process
        discovered_process_pydantic = discover_process_from_events(raw_events)

        # Create the ProcessDB entry
        db_process = ProcessDB(**discovered_process_pydantic.dict(exclude_unset=True, exclude={"id", "steps"}))
        db.add(db_process)
        db.commit()
        db.refresh(db_process)

        # Create ProcessStepDB entries
        if hasattr(discovered_process_pydantic, 'steps') and discovered_process_pydantic.steps:
            for step_pydantic in discovered_process_pydantic.steps:
                db_step = ProcessStepDB(**step_pydantic.dict(exclude_unset=True, exclude={"id"}), process_id=db_process.id)
                db.add(db_step)
                db.commit()
                db.refresh(db_step)
        
        # Refresh the process to include its newly created steps for the response
        db.refresh(db_process)
        logger.info(f"Discovered and created process from raw events: {db_process.name} (ID: {db_process.id})")
        return db_process
    except Exception as e:
        db.rollback() # Rollback in case of error during step creation
        logger.error(f"Error discovering process from raw events: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/processes/{process_id}/documentation")
def get_process_documentation(process_id: int, db: Session = Depends(get_db)):
    try:
        process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
        if not process:
            logger.warning(f"Process with ID {process_id} not found for documentation generation.")
            raise HTTPException(status_code=404, detail="Process not found")
        
        # Ensure steps are loaded
        db.refresh(process) # This should load the steps relationship
        
        documentation = generate_process_documentation(process, process.steps)
        logger.info(f"Generated documentation for process ID: {process_id}")
        return {"process_id": process_id, "documentation": documentation}
    except Exception as e:
        logger.error(f"Error generating documentation for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/metrics/record", response_model=ProcessMetric)
def record_process_metric(metric: ProcessMetric, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    try:
        # Validate process_id and step_id if provided
        if metric.process_id:
            process = db.query(ProcessDB).filter(ProcessDB.id == metric.process_id).first()
            if not process:
                logger.warning(f"Process with ID {metric.process_id} not found for metric recording.")
                raise HTTPException(status_code=404, detail="Process not found for this metric.")
        if metric.step_id:
            step = db.query(ProcessStepDB).filter(ProcessStepDB.id == metric.step_id).first()
            if not step:
                logger.warning(f"Process step with ID {metric.step_id} not found for metric recording.")
                raise HTTPException(status_code=404, detail="Process step not found for this metric.")

        db_metric = ProcessMetricDB(**metric.dict(exclude_unset=True))
        db.add(db_metric)
        db.commit()
        db.refresh(db_metric)
        logger.info(f"Recorded metric '{db_metric.metric_name}' for process ID: {db_metric.process_id} / step ID: {db_metric.step_id}")
        return db_metric
    except Exception as e:
        logger.error(f"Error recording process metric: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/processes/{process_id}/metrics", response_model=List[ProcessMetric])
def get_process_metrics(process_id: int, db: Session = Depends(get_db)):
    try:
        process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
        if not process:
            logger.warning(f"Process with ID {process_id} not found when getting metrics.")
            raise HTTPException(status_code=404, detail="Process not found")
        
        metrics = db.query(ProcessMetricDB).filter(
            (ProcessMetricDB.process_id == process_id) | 
            (ProcessMetricDB.step_id.in_([step.id for step in process.steps]))
        ).all()
        logger.info(f"Retrieved metrics for process ID: {process_id}")
        return metrics
    except Exception as e:
        logger.error(f"Error retrieving metrics for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/processes/{process_id}/predict-outcome")
def get_process_prediction(process_id: int, db: Session = Depends(get_db)):
    try:
        # Check if process exists
        process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
        if not process:
            logger.warning(f"Process with ID {process_id} not found for prediction.")
            raise HTTPException(status_code=404, detail="Process not found")
        
        prediction = predict_process_outcome(process_id)
        logger.info(f"Generated prediction for process ID: {process_id}")
        return prediction
    except Exception as e:
        logger.error(f"Error predicting outcome for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/processes/{process_id}/trigger-rpa")
def trigger_rpa_process(process_id: int, db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    try:
        process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
        if not process:
            logger.warning(f"Process with ID {process_id} not found for RPA trigger.")
            raise HTTPException(status_code=404, detail="Process not found")
        
        # Simulate interaction with an external RPA platform
        logger.info(f"Simulating RPA trigger for Process ID: {process_id}")
        # In a real scenario, this would involve calling an RPA platform's API
        
        return {"message": f"RPA trigger simulated for process {process_id}", "status": "triggered"}
    except Exception as e:
        logger.error(f"Error triggering RPA for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/process-templates")
def get_process_templates():
    try:
        # Simulate a list of process templates from a marketplace
        templates = [
            {"id": "template-001", "name": "Employee Onboarding", "description": "Standard process for new employee onboarding.", "category": "HR"},
            {"id": "template-002", "name": "Invoice Processing", "description": "Automated invoice processing workflow.", "category": "Finance"},
            {"id": "template-003", "name": "Customer Support Ticket Resolution", "description": "Workflow for resolving customer support tickets.", "category": "Customer Service"}
        ]
        logger.info("Retrieved process templates.")
        return templates
    except Exception as e:
        logger.error(f"Error retrieving process templates: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.get("/processes/{process_id}/compliance-check")
def get_process_compliance(process_id: int, db: Session = Depends(get_db)):
    try:
        process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
        if not process:
            logger.warning(f"Process with ID {process_id} not found for compliance check.")
            raise HTTPException(status_code=404, detail="Process not found")
        
        # Simulate a compliance check
        compliance_status = "Compliant" if process_id % 2 == 0 else "Non-Compliant - Requires Review"
        issues = []
        if compliance_status == "Non-Compliant - Requires Review":
            issues.append("Missing audit trail for critical steps.")
            issues.append("Data privacy concerns in step 3.")

        logger.info(f"Performed compliance check for process ID: {process_id}. Status: {compliance_status}")
        return {"process_id": process_id, "status": compliance_status, "issues": issues}
    except Exception as e:
        logger.error(f"Error performing compliance check for process {process_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")



from .models import RawEvent, RawEventDB, ProcessMetric, ProcessMetricDB # Add RawEvent and RawEventDB import
from .ml.process_mining import discover_process_from_events
from .ml.nlp_documentation import generate_process_documentation
from .ml.prediction_model import predict_process_outcome

@app.post("/ingest/event")
def ingest_event(event: RawEvent, db: Session = Depends(get_db)):
    try:
        db_event = RawEventDB(**event.dict(exclude_unset=True))
        db.add(db_event)
        db.commit()
        db.refresh(db_event)
        logger.info(f"Event ingested: {db_event.event_type} (ID: {db_event.id})")
        return {"status": "Event received and stored", "event_id": db_event.id}
    except Exception as e:
        logger.error(f"Error ingesting event: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {e}")

@app.post("/upload-process-data")
async def upload_process_data(file: UploadFile = File(...), db: Session = Depends(get_db), api_key: str = Depends(get_api_key)):
    try:
        if not file.filename.endswith(".json"):
            logger.warning(f"Attempted to upload non-JSON file: {file.filename}")
            raise HTTPException(status_code=400, detail="Only JSON files are accepted.")

        content = await file.read()
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON format in uploaded file: {file.filename}")
            raise HTTPException(status_code=400, detail="Invalid JSON format.")

        if not isinstance(data, list):
            logger.warning(f"Uploaded JSON is not a list: {file.filename}")
            raise HTTPException(status_code=400, detail="JSON must be a list of processes.")

        created_processes = []
        for process_data in data:
            try:
                # Create Process
                process_model = Process(**{k: v for k, v in process_data.items() if k != "steps"})
                db_process = ProcessDB(**process_model.dict(exclude_unset=True))
                db.add(db_process)
                db.commit()
                db.refresh(db_process)
                
                # Create Process Steps
                if "steps" in process_data and isinstance(process_data["steps"], list):
                    for step_data in process_data["steps"]:
                        step_model = ProcessStep(**{k: v for k, v in step_data.items() if k != "id"}, process_id=db_process.id)
                        db_step = ProcessStepDB(**step_model.dict(exclude_unset=True))
                        db.add(db_step)
                        db.commit()
                        db.refresh(db_step)
                created_processes.append(db_process.id)
                logger.info(f"Uploaded and processed process: {db_process.name} (ID: {db_process.id})")
            except Exception as e:
                db.rollback()
                logger.error(f"Error processing process data from uploaded file {file.filename}: {e}")
                raise HTTPException(status_code=400, detail=f"Error processing data: {e}")

        return {"message": f"Successfully uploaded and processed {len(created_processes)} processes.", "process_ids": created_processes}
    except HTTPException:
        # Re-raise HTTPException to be handled by FastAPI
        raise
    except Exception as e:
        logger.error(f"Unexpected error during file upload: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error during file upload: {e}")
