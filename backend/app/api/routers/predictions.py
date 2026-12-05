from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.prediction import PredictionInput, PredictionOut, SavePropertyRequest, SavedPropertyOut
from app.services.prediction_record_service import PredictionRecordService, prediction_to_out

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.get("/dashboard")
def get_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return PredictionRecordService.get_user_dashboard(db, current_user)


@router.post("", response_model=PredictionOut, status_code=status.HTTP_201_CREATED)
def create_prediction(
    payload: PredictionInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return PredictionRecordService.create_prediction(db, current_user, payload)


@router.get("")
def list_predictions(
    search: Optional[str] = Query(default=None, max_length=80),
    ville: Optional[str] = Query(default=None, max_length=80),
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return PredictionRecordService.list_user_predictions(
        db,
        current_user,
        search=search,
        ville=ville,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )


@router.get("/saved/list", response_model=List[SavedPropertyOut])
def list_saved_properties(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return PredictionRecordService.list_saved_properties(db, current_user)


@router.post("/saved", response_model=SavedPropertyOut, status_code=status.HTTP_201_CREATED)
def save_property(
    payload: SavePropertyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return PredictionRecordService.save_property(db, current_user, payload)


@router.delete("/saved/{saved_id}")
def delete_saved_property(
    saved_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    PredictionRecordService.remove_saved_property(db, current_user, saved_id)
    return {"message": "Saved property removed."}


@router.get("/{prediction_id}", response_model=PredictionOut)
def get_prediction(
    prediction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pred = PredictionRecordService.get_user_prediction(db, current_user, prediction_id)
    return prediction_to_out(pred)


@router.delete("/{prediction_id}")
def delete_prediction(
    prediction_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    PredictionRecordService.delete_user_prediction(db, current_user, prediction_id)
    return {"message": "Estimation deleted."}
