from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PredictionInput(BaseModel):
    ville: str = Field(..., min_length=2, max_length=80)
    quartier: str = Field(..., min_length=2, max_length=120)
    type_bien: str = Field(..., min_length=2, max_length=64)
    standing: str = Field(..., min_length=2, max_length=64)
    superficie: int = Field(..., ge=15, le=2000, description="Surface area in m²")
    nb_chambres: int = Field(..., ge=1, le=20)
    nb_salles_bain: int = Field(..., ge=1, le=15)
    etage: int = Field(..., ge=0, le=50)
    parking: bool = False
    ascenseur: bool = False
    terrasse: bool = False
    annee: Optional[int] = Field(None, ge=2020, le=2030)
    mois: Optional[int] = Field(None, ge=1, le=12)
    notes: Optional[str] = Field(None, max_length=500)


class PredictionOut(BaseModel):
    id: str
    reference_code: str
    ville: str
    quartier: str
    type_bien: str
    standing: str
    superficie: int
    nb_chambres: int
    nb_salles_bain: int
    etage: int
    parking: bool
    ascenseur: bool
    terrasse: bool
    annee: int
    mois: int
    estimated_price_mad: float
    price_per_m2_mad: float
    indicative_range_low_mad: float
    indicative_range_high_mad: float
    indicative_range_label: str = "Indicative range (±10%, heuristic)"
    indicative_score: int
    indicative_score_label: str = "Indicative property quality score (0-100, heuristic)"
    model_version: str
    comparables: Dict[str, Any]
    notes: Optional[str] = None
    is_saved: bool = False
    created_at: datetime


class SavePropertyRequest(BaseModel):
    prediction_id: str
    label: str = Field(..., min_length=1, max_length=120)
    notes: Optional[str] = Field(None, max_length=500)


class SavedPropertyOut(BaseModel):
    id: str
    prediction_id: str
    label: str
    notes: Optional[str] = None
    created_at: datetime
    prediction: PredictionOut


class ReportOut(BaseModel):
    id: str
    prediction_id: str
    report_number: str
    title: str
    file_size_bytes: int
    created_at: datetime
