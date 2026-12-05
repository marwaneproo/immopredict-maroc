from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MarketSummaryRequest(BaseModel):
    ville: Optional[str] = None
    quartier: Optional[str] = None
    type_bien: Optional[str] = None
    standing: Optional[str] = None
    annee: Optional[int] = Field(None, ge=2020, le=2026)
    min_price: Optional[float] = Field(None, ge=0)
    max_price: Optional[float] = Field(None, ge=0)
    min_surface: Optional[float] = Field(None, ge=0)
    max_surface: Optional[float] = Field(None, ge=0)


class MarketOverviewOut(BaseModel):
    data_disclaimer: str
    total_listings: int
    filtered_listings: int
    avg_price_mad: float
    median_price_mad: float
    avg_price_per_m2_mad: float
    median_price_per_m2_mad: float
    avg_surface_m2: float
    median_surface_m2: float
    cities_count: int
    neighborhoods_count: int
    city_comparison: List[Dict[str, Any]]
    neighborhood_comparison: List[Dict[str, Any]]
    property_type_distribution: List[Dict[str, Any]]
    standing_segmentation: List[Dict[str, Any]]
    price_distribution: List[Dict[str, Any]]
    yearly_trends: List[Dict[str, Any]]
    amenities_impact: List[Dict[str, Any]]
    comparable_listings: List[Dict[str, Any]]
