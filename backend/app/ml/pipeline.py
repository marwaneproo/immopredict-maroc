import hashlib
import logging
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

from app.core.config import get_settings
from app.core.errors import AppError

logger = logging.getLogger("immopredict.ml")

_LEGACY_ENCODER_DEFAULTS = {
    "min_group_lumping_": {},
    "composite_columns_": {},
    "composite_members_": set(),
    "composite_cols": None,
    "keep_components": False,
    "use_all_cols": False,
    "min_group_size": None,
    "min_group_name": None,
    "combine_min_nan_groups": None,
    "index_start": 1,
}

# Coordinates preserved from legacy/config.py
CITY_COORDINATES: Dict[str, Dict[str, float]] = {
    "Casablanca": {"lat": 33.5731, "lon": -7.5898},
    "Rabat": {"lat": 34.0209, "lon": -6.8416},
    "Marrakech": {"lat": 31.6295, "lon": -7.9811},
    "Fes": {"lat": 34.0181, "lon": -5.0078},
    "Tanger": {"lat": 35.7595, "lon": -5.8340},
    "Agadir": {"lat": 30.4278, "lon": -9.5981},
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _patch_legacy_encoders(artifacts: Dict[str, Any]) -> None:
    """Apply backward-compatible defaults for TargetEncoder/OrdinalEncoder pickled in older category_encoders."""
    encoders = [
        artifacts.get("te"),
        artifacts.get("oe"),
        getattr(artifacts.get("te"), "ordinal_encoder", None),
    ]
    for enc in encoders:
        if enc is None:
            continue
        for attr, default_val in _LEGACY_ENCODER_DEFAULTS.items():
            if not hasattr(enc, attr):
                setattr(enc, attr, default_val)


class MLRegistry:
    """Singleton-style registry holding the verified CatBoost artifacts and dataset."""

    def __init__(self) -> None:
        self.artifacts: Optional[Dict[str, Any]] = None
        self.dataset: Optional[pd.DataFrame] = None
        self.loaded_at: Optional[datetime] = None
        self.artifact_sha256: Optional[str] = None
        self.dataset_rows: int = 0
        self.last_error: Optional[str] = None

    def load(self, force: bool = False) -> None:
        if self.artifacts is not None and self.dataset is not None and not force:
            return
        settings = get_settings()
        artifact_path = Path(settings.ML_ARTIFACT_PATH)
        dataset_path = Path(settings.DATASET_PATH)

        if not artifact_path.exists():
            self.last_error = f"ML artifact missing at {artifact_path}"
            raise RuntimeError(self.last_error)

        actual_sha = _sha256_file(artifact_path)
        expected_sha = settings.ML_ARTIFACT_SHA256.strip().lower()
        if expected_sha and actual_sha.lower() != expected_sha:
            self.last_error = (
                f"ML artifact SHA-256 mismatch: expected {expected_sha}, got {actual_sha}. "
                "Refusing to unpickle untrusted file."
            )
            raise RuntimeError(self.last_error)

        artifacts = joblib.load(artifact_path)
        required_keys = {
            "model",
            "te",
            "oe",
            "features",
            "standing_order",
            "villes",
            "types",
            "standings",
            "quartiers_par_ville",
        }
        missing = required_keys - set(artifacts.keys())
        if missing:
            self.last_error = f"ML artifact missing keys: {sorted(missing)}"
            raise RuntimeError(self.last_error)

        _patch_legacy_encoders(artifacts)
        self.artifacts = artifacts
        self.artifact_sha256 = actual_sha

        if not dataset_path.exists():
            self.last_error = f"Dataset missing at {dataset_path}"
            raise RuntimeError(self.last_error)

        df = pd.read_csv(dataset_path, parse_dates=["date_publication"])
        self.dataset = df
        self.dataset_rows = int(len(df))
        self.loaded_at = datetime.now(timezone.utc)
        self.last_error = None
        logger.info(
            "Loaded CatBoost model (sha256=%s...) and dataset (%d rows)",
            actual_sha[:12],
            self.dataset_rows,
        )

    def ensure_loaded(self) -> None:
        if self.artifacts is None or self.dataset is None:
            self.load()

    def get_metadata(self) -> Dict[str, Any]:
        self.ensure_loaded()
        assert self.artifacts is not None
        settings = get_settings()
        return {
            "model_name": "CatBoostRegressor",
            "model_version": settings.MODEL_VERSION,
            "artifact_sha256": self.artifact_sha256,
            "features": list(self.artifacts["features"]),
            "villes": list(self.artifacts["villes"]),
            "types": list(self.artifacts["types"]),
            "standings": list(self.artifacts["standings"]),
            "quartiers_par_ville": {
                k: list(v) for k, v in self.artifacts["quartiers_par_ville"].items()
            },
            "city_coordinates": CITY_COORDINATES,
            "dataset_rows": self.dataset_rows,
            "loaded_at": self.loaded_at.isoformat() if self.loaded_at else None,
            "documented_metrics": {
                "notebook_test_split": {"r2": 0.9794, "mape": 8.85},
                "full_dataset_verified": {"r2": 0.9769, "mae_mad": 388209, "rmse_mad": 932164, "mape": 8.71},
                "data_source_note": "Evaluated on historical listing dataset data_national_immobilier.csv (36,973 listings, 2020-2026).",
            },
        }


ml_registry = MLRegistry()


class PredictionService:
    """Preserves the exact feature engineering and CatBoost inference pipeline from legacy/utils/prediction.py."""

    @staticmethod
    def validate_inputs(payload: Dict[str, Any]) -> Dict[str, Any]:
        ml_registry.ensure_loaded()
        artifacts = ml_registry.artifacts
        assert artifacts is not None

        ville = payload["ville"]
        quartier = payload["quartier"]
        type_bien = payload["type_bien"]
        standing = payload["standing"]

        if ville not in artifacts["villes"]:
            raise AppError(f"Unsupported city '{ville}'. Supported: {artifacts['villes']}", 422, "invalid_city")

        valid_quartiers = artifacts["quartiers_par_ville"].get(ville, [])
        if quartier not in valid_quartiers:
            raise AppError(
                f"Neighborhood '{quartier}' does not belong to '{ville}'.",
                422,
                "invalid_neighborhood",
            )

        if type_bien not in artifacts["types"]:
            raise AppError(f"Unsupported property type '{type_bien}'.", 422, "invalid_property_type")

        if standing not in artifacts["standings"]:
            raise AppError(f"Unsupported standing '{standing}'.", 422, "invalid_standing")

        return payload

    @staticmethod
    def build_features(infos: Dict[str, Any]) -> pd.DataFrame:
        ml_registry.ensure_loaded()
        artifacts = ml_registry.artifacts
        assert artifacts is not None

        stand_ord = artifacts["standing_order"]
        annee = int(infos.get("annee") or datetime.now(timezone.utc).year)
        mois = int(infos.get("mois") or datetime.now(timezone.utc).month)
        nb_chambres = int(infos["nb_chambres"])
        nb_salles_bain = int(infos["nb_salles_bain"])
        superficie = float(infos["superficie"])

        
        row = {
            "superficie": superficie,
            "nb_chambres": nb_chambres,
            "nb_salles_bain": nb_salles_bain,
            "etage": int(infos["etage"]),
            "standing_num": stand_ord[infos["standing"]],
            "amenities_score": (
                int(bool(infos.get("parking", False)))
                + int(bool(infos.get("ascenseur", False)))
                + int(bool(infos.get("terrasse", False)))
            ),
            "superficie_par_chambre": round(superficie / nb_chambres, 1),
            "ratio_sdb_chambre": round(nb_salles_bain / nb_chambres, 2),
            "annee": annee,
            "mois": mois,
            "trimestre": (mois - 1) // 3 + 1,
            "ville": infos["ville"],
            "quartier": infos["quartier"],
            "type_bien": infos["type_bien"],
        }
        return pd.DataFrame([row])[artifacts["features"]]

    @staticmethod
    def compute_comparables(infos: Dict[str, Any], predicted_price_m2: float) -> Dict[str, Any]:
        ml_registry.ensure_loaded()
        df = ml_registry.dataset
        assert df is not None

        scope = "neighborhood_and_type"
        subset = df[
            (df["ville"] == infos["ville"])
            & (df["quartier"] == infos["quartier"])
            & (df["type_bien"] == infos["type_bien"])
        ]
        if len(subset) < 10:
            scope = "city_and_type"
            subset = df[(df["ville"] == infos["ville"]) & (df["type_bien"] == infos["type_bien"])]

        if len(subset) == 0:
            return {
                "scope": "insufficient_data",
                "comparable_count": 0,
                "sufficient_data": False,
                "note": "Insufficient historical listing comparables for this selection.",
            }

        median_price = float(subset["prix"].median())
        mean_price = float(subset["prix"].mean())
        median_ppm2 = float(subset["prix_par_m2"].median())
        mean_ppm2 = float(subset["prix_par_m2"].mean())
        percentile_ppm2 = float((subset["prix_par_m2"] <= predicted_price_m2).mean() * 100.0)

        return {
            "scope": scope,
            "comparable_count": int(len(subset)),
            "sufficient_data": len(subset) >= 15,
            "median_price_mad": round(median_price, 2),
            "mean_price_mad": round(mean_price, 2),
            "median_price_per_m2_mad": round(median_ppm2, 2),
            "mean_price_per_m2_mad": round(mean_ppm2, 2),
            "price_per_m2_percentile": round(percentile_ppm2, 1),
            "data_nature": "historical_listings_2020_2026",
        }

    @classmethod
    def predict(cls, infos: Dict[str, Any]) -> Dict[str, Any]:
        cls.validate_inputs(infos)
        artifacts = ml_registry.artifacts
        assert artifacts is not None

        X = cls.build_features(infos)
        X = artifacts["te"].transform(X)
        X = artifacts["oe"].transform(X)

        log_prix = artifacts["model"].predict(X)[0]
        prix = float(np.expm1(log_prix))
        superficie = float(infos["superficie"])
        prix_m2 = prix / superficie

        # Preserve exact legacy indicative ±10% range & indicative property score
        ic_bas = prix * 0.90
        ic_haut = prix * 1.10

        score_equip = (
            int(bool(infos.get("parking", False)))
            + int(bool(infos.get("ascenseur", False)))
            + int(bool(infos.get("terrasse", False)))
        )
        indicative_score = min(
            100,
            int(artifacts["standing_order"][infos["standing"]] * 18 + score_equip * 8 + 10),
        )

        comparables = cls.compute_comparables(infos, prix_m2)

        def _dec(v: float) -> Decimal:
            return Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        settings = get_settings()
        return {
            "estimated_price_mad": _dec(prix),
            "price_per_m2_mad": _dec(prix_m2),
            "indicative_range_low_mad": _dec(ic_bas),
            "indicative_range_high_mad": _dec(ic_haut),
            "indicative_score": indicative_score,
            "model_version": settings.MODEL_VERSION,
            "comparables": comparables,
        }
