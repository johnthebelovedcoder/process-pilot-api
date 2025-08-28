from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.dialects.sqlite import JSON # For List[str] and Map
from sqlalchemy.orm import relationship
from .database import Base

class MetricType(str, Enum):
    PROCESS = "process"
    STEP = "step"

class Process(BaseModel): # Pydantic model for API
    id: Optional[int] = None
    name: str
    description: str
    owner: str
    stakeholders: List[str]
    version: str
    last_updated: datetime
    manual_steps: int = 0
    automated_steps: int = 0

class ProcessDB(Base): # SQLAlchemy model for database
    __tablename__ = "processes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    description = Column(String)
    owner = Column(String)
    stakeholders = Column(JSON) # Storing list as JSON
    version = Column(String)
    last_updated = Column(DateTime)
    manual_steps = Column(Integer, default=0)
    automated_steps = Column(Integer, default=0)

    steps = relationship("ProcessStepDB", back_populates="process") # New line

class RawEvent(BaseModel): # Pydantic model for API
    event_type: str
    timestamp: datetime
    payload: Dict[str, Any]

class RawEventDB(Base): # SQLAlchemy model for database
    __tablename__ = "raw_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, index=True)
    timestamp = Column(DateTime)
    payload = Column(JSON)

class ProcessStep(BaseModel):
    id: Optional[int] = None
    process_id: int
    step_number: int
    description: str
    step_type: str
    system: str
    duration_seconds: float
    owner: str
    is_exception_path: bool = False

class ProcessStepDB(Base):
    __tablename__ = "process_steps"

    id = Column(Integer, primary_key=True, index=True)
    process_id = Column(Integer, ForeignKey("processes.id"))
    step_number = Column(Integer)
    description = Column(String)
    step_type = Column(String)
    system = Column(String)
    duration_seconds = Column(Float)
    owner = Column(String)
    is_exception_path = Column(Boolean, default=False)

    process = relationship("ProcessDB", back_populates="steps")

class ProcessMetric(BaseModel):
    id: Optional[int] = None
    process_id: Optional[int] = None
    step_id: Optional[int] = None
    metric_name: str
    metric_value: float
    timestamp: datetime
    metric_type: MetricType

class ProcessMetricDB(Base):
    __tablename__ = "process_metrics"

    id = Column(Integer, primary_key=True, index=True)
    process_id = Column(Integer, ForeignKey("processes.id"), nullable=True)
    step_id = Column(Integer, ForeignKey("process_steps.id"), nullable=True)
    metric_name = Column(String, index=True)
    metric_value = Column(Float)
    timestamp = Column(DateTime, default=datetime.now)
    metric_type: MetricType

    process = relationship("ProcessDB")
    step = relationship("ProcessStepDB")

class User(BaseModel):
    id: Optional[int] = None
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = False

class UserInDB(User):
    hashed_password: str

class UserDB(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    full_name = Column(String)
    hashed_password = Column(String)
    disabled = Column(Boolean, default=False)

class UserCreate(User):
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
