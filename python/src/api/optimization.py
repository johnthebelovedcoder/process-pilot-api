from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from ..ml.optimization_model import get_optimization_suggestions as get_model_suggestions
from ..api.database import get_db
from ..api.models import ProcessDB

router = APIRouter()

@router.get("/processes/{process_id}/optimization-suggestions")
def get_optimization_suggestions(process_id: int, db: Session = Depends(get_db)):
    process = db.query(ProcessDB).filter(ProcessDB.id == process_id).first()
    if not process:
        raise HTTPException(status_code=404, detail="Process not found")
    return get_model_suggestions(process)
