from functools import lru_cache
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from app.ml.pipeline import CITY_COORDINATES, ml_registry
from app.schemas.market import MarketOverviewOut, MarketSummaryRequest

LISTING_DATA_DISCLAIMER = (
    "Source: Historical property listing dataset (data_national_immobilier.csv, 36,973 listings, 2020-2026). "
    "Figures represent advertised listing prices and do not constitute verified notarized sale transactions."
)


class MarketService:
    @staticmethod
    def get_public_coverage() -> Dict[str, Any]:
        """Real dataset statistics for the public landing page and metadata."""
        return _cached_public_coverage()

    @staticmethod
    def analyze(filters: MarketSummaryRequest, advanced_access: bool = True) -> MarketOverviewOut:
        ml_registry.ensure_loaded()
        df = ml_registry.dataset
        assert df is not None

        total_listings = int(len(df))
        filtered = df
        if filters.ville:
            filtered = filtered[filtered["ville"] == filters.ville]
        if filters.quartier:
            filtered = filtered[filtered["quartier"] == filters.quartier]
        if filters.type_bien:
            filtered = filtered[filtered["type_bien"] == filters.type_bien]
        if filters.standing:
            filtered = filtered[filtered["standing"] == filters.standing]
        if filters.annee:
            filtered = filtered[filtered["annee"] == filters.annee]
        if filters.min_price is not None:
            filtered = filtered[filtered["prix"] >= filters.min_price]
        if filters.max_price is not None:
            filtered = filtered[filtered["prix"] <= filters.max_price]
        if filters.min_surface is not None:
            filtered = filtered[filtered["superficie"] >= filters.min_surface]
        if filters.max_surface is not None:
            filtered = filtered[filtered["superficie"] <= filters.max_surface]

        if len(filtered) == 0:
            return MarketOverviewOut(
                data_disclaimer=LISTING_DATA_DISCLAIMER,
                total_listings=total_listings,
                filtered_listings=0,
                avg_price_mad=0.0,
                median_price_mad=0.0,
                avg_price_per_m2_mad=0.0,
                median_price_per_m2_mad=0.0,
                avg_surface_m2=0.0,
                median_surface_m2=0.0,
                cities_count=0,
                neighborhoods_count=0,
                city_comparison=[],
                neighborhood_comparison=[],
                property_type_distribution=[],
                standing_segmentation=[],
                price_distribution=[],
                yearly_trends=[],
                amenities_impact=[],
                comparable_listings=[],
            )

        city_grp = (
            filtered.groupby("ville")
            .agg(
                listings=("prix", "count"),
                median_price_mad=("prix", "median"),
                avg_price_mad=("prix", "mean"),
                median_price_per_m2_mad=("prix_par_m2", "median"),
                avg_price_per_m2_mad=("prix_par_m2", "mean"),
            )
            .reset_index()
            .sort_values("median_price_per_m2_mad", ascending=False)
        )
        city_comparison = [
            {
                "ville": row["ville"],
                "listings": int(row["listings"]),
                "median_price_mad": round(float(row["median_price_mad"]), 2),
                "avg_price_mad": round(float(row["avg_price_mad"]), 2),
                "median_price_per_m2_mad": round(float(row["median_price_per_m2_mad"]), 2),
                "avg_price_per_m2_mad": round(float(row["avg_price_per_m2_mad"]), 2),
                "lat": CITY_COORDINATES.get(row["ville"], {}).get("lat"),
                "lon": CITY_COORDINATES.get(row["ville"], {}).get("lon"),
            }
            for _, row in city_grp.iterrows()
        ]

        nbr_limit = 20 if advanced_access else 6
        nbr_grp = (
            filtered.groupby(["ville", "quartier"])
            .agg(
                listings=("prix", "count"),
                median_price_mad=("prix", "median"),
                median_price_per_m2_mad=("prix_par_m2", "median"),
            )
            .reset_index()
            .sort_values("median_price_per_m2_mad", ascending=False)
            .head(nbr_limit)
        )
        neighborhood_comparison = [
            {
                "ville": r["ville"],
                "quartier": r["quartier"],
                "listings": int(r["listings"]),
                "median_price_mad": round(float(r["median_price_mad"]), 2),
                "median_price_per_m2_mad": round(float(r["median_price_per_m2_mad"]), 2),
            }
            for _, r in nbr_grp.iterrows()
        ]

        type_grp = (
            filtered.groupby("type_bien")
            .agg(count=("prix", "count"), median_price_mad=("prix", "median"), median_ppm2=("prix_par_m2", "median"))
            .reset_index()
            .sort_values("count", ascending=False)
        )
        property_type_distribution = [
            {
                "type_bien": r["type_bien"],
                "count": int(r["count"]),
                "share_pct": round(float(r["count"]) / len(filtered) * 100, 1),
                "median_price_mad": round(float(r["median_price_mad"]), 2),
                "median_price_per_m2_mad": round(float(r["median_ppm2"]), 2),
            }
            for _, r in type_grp.iterrows()
        ]

        stand_grp = (
            filtered.groupby("standing")
            .agg(count=("prix", "count"), median_price_mad=("prix", "median"), median_ppm2=("prix_par_m2", "median"))
            .reset_index()
            .sort_values("median_ppm2", ascending=True)
        )
        standing_segmentation = [
            {
                "standing": r["standing"],
                "count": int(r["count"]),
                "median_price_mad": round(float(r["median_price_mad"]), 2),
                "median_price_per_m2_mad": round(float(r["median_ppm2"]), 2),
            }
            for _, r in stand_grp.iterrows()
        ]

        # Price distribution buckets (MAD)
        bins = [0, 1_000_000, 2_000_000, 3_500_000, 5_000_000, 10_000_000, float("inf")]
        labels = ["< 1M", "1M - 2M", "2M - 3.5M", "3.5M - 5M", "5M - 10M", "> 10M"]
        bucketed = pd.cut(filtered["prix"], bins=bins, labels=labels, right=False)
        counts = bucketed.value_counts().reindex(labels, fill_value=0)
        price_distribution = [
            {"bucket": str(label), "count": int(counts[label])} for label in labels
        ]

        year_grp = (
            filtered.groupby("annee")
            .agg(
                listings=("prix", "count"),
                median_price_mad=("prix", "median"),
                median_price_per_m2_mad=("prix_par_m2", "median"),
            )
            .reset_index()
            .sort_values("annee")
        )
        yearly_trends = [
            {
                "annee": int(r["annee"]),
                "listings": int(r["listings"]),
                "median_price_mad": round(float(r["median_price_mad"]), 2),
                "median_price_per_m2_mad": round(float(r["median_price_per_m2_mad"]), 2),
            }
            for _, r in year_grp.iterrows()
        ]

        amenities_impact: List[Dict[str, Any]] = []
        if advanced_access:
            for col, label in [("parking", "Parking"), ("ascenseur", "Ascenseur"), ("terrasse", "Terrasse")]:
                with_a = filtered[filtered[col] == 1]["prix_par_m2"]
                without_a = filtered[filtered[col] == 0]["prix_par_m2"]
                med_with = float(with_a.median()) if len(with_a) else 0.0
                med_without = float(without_a.median()) if len(without_a) else 0.0
                diff_pct = ((med_with / med_without) - 1.0) * 100.0 if med_without > 0 else 0.0
                amenities_impact.append(
                    {
                        "amenity": label,
                        "median_ppm2_with": round(med_with, 2),
                        "median_ppm2_without": round(med_without, 2),
                        "premium_pct": round(diff_pct, 1),
                    }
                )

        sample_limit = 15 if advanced_access else 5
        sample_df = filtered.sort_values("date_publication", ascending=False).head(sample_limit)
        comparable_listings = [
            {
                "ville": r["ville"],
                "quartier": r["quartier"],
                "type_bien": r["type_bien"],
                "standing": r["standing"],
                "superficie": int(r["superficie"]),
                "nb_chambres": int(r["nb_chambres"]),
                "prix_mad": round(float(r["prix"]), 2),
                "prix_par_m2_mad": round(float(r["prix_par_m2"]), 2),
                "annee": int(r["annee"]),
                "parking": bool(r["parking"]),
                "ascenseur": bool(r["ascenseur"]),
                "terrasse": bool(r["terrasse"]),
            }
            for _, r in sample_df.iterrows()
        ]

        return MarketOverviewOut(
            data_disclaimer=LISTING_DATA_DISCLAIMER,
            total_listings=total_listings,
            filtered_listings=int(len(filtered)),
            avg_price_mad=round(float(filtered["prix"].mean()), 2),
            median_price_mad=round(float(filtered["prix"].median()), 2),
            avg_price_per_m2_mad=round(float(filtered["prix_par_m2"].mean()), 2),
            median_price_per_m2_mad=round(float(filtered["prix_par_m2"].median()), 2),
            avg_surface_m2=round(float(filtered["superficie"].mean()), 1),
            median_surface_m2=round(float(filtered["superficie"].median()), 1),
            cities_count=int(filtered["ville"].nunique()),
            neighborhoods_count=int(filtered["quartier"].nunique()),
            city_comparison=city_comparison,
            neighborhood_comparison=neighborhood_comparison,
            property_type_distribution=property_type_distribution,
            standing_segmentation=standing_segmentation,
            price_distribution=price_distribution,
            yearly_trends=yearly_trends,
            amenities_impact=amenities_impact,
            comparable_listings=comparable_listings,
        )


@lru_cache(maxsize=1)
def _cached_public_coverage() -> Dict[str, Any]:
    meta = ml_registry.get_metadata()
    overview = MarketService.analyze(MarketSummaryRequest(), advanced_access=True)
    return {
        "dataset_rows": meta["dataset_rows"],
        "cities_count": len(meta["villes"]),
        "neighborhoods_count": sum(len(v) for v in meta["quartiers_par_ville"].values()),
        "villes": meta["villes"],
        "types": meta["types"],
        "standings": meta["standings"],
        "quartiers_par_ville": meta["quartiers_par_ville"],
        "years_range": [2020, 2026],
        "model_metrics": meta["documented_metrics"],
        "city_comparison": overview.city_comparison,
        "property_type_distribution": overview.property_type_distribution,
        "yearly_trends": overview.yearly_trends,
        "data_disclaimer": LISTING_DATA_DISCLAIMER,
    }
