import sys
from pathlib import Path

from app.ml.pipeline import PredictionService, ml_registry


def test_ml_pipeline_matches_legacy_predire():
    legacy_dir = Path(__file__).resolve().parents[2] / "legacy"
    sys.path.insert(0, str(legacy_dir))
    from utils.prediction import predire as legacy_predire  # type: ignore

    ml_registry.ensure_loaded()
    sample = {
        "ville": "Casablanca",
        "quartier": "Anfa",
        "type_bien": "Appartement",
        "standing": "Haut standing",
        "superficie": 140,
        "nb_chambres": 3,
        "nb_salles_bain": 2,
        "etage": 4,
        "parking": True,
        "ascenseur": True,
        "terrasse": True,
        "annee": 2026,
        "mois": 6,
    }
    legacy_res = legacy_predire(ml_registry.artifacts, sample)
    new_res = PredictionService.predict(sample)

    assert abs(float(new_res["estimated_price_mad"]) - legacy_res["prix"]) < 0.05
    assert abs(float(new_res["price_per_m2_mad"]) - legacy_res["prix_m2"]) < 0.05
    assert new_res["indicative_score"] == legacy_res["score"]


def test_prediction_monotonicity_and_business_sanity():
    small_apt = PredictionService.predict(
        {
            "ville": "Fes",
            "quartier": ml_registry.artifacts["quartiers_par_ville"]["Fes"][0],
            "type_bien": "Studio",
            "standing": "Economique",
            "superficie": 35,
            "nb_chambres": 1,
            "nb_salles_bain": 1,
            "etage": 1,
            "parking": False,
            "ascenseur": False,
            "terrasse": False,
        }
    )
    large_villa = PredictionService.predict(
        {
            "ville": "Casablanca",
            "quartier": "Anfa",
            "type_bien": "Villa",
            "standing": "Luxe",
            "superficie": 450,
            "nb_chambres": 6,
            "nb_salles_bain": 5,
            "etage": 0,
            "parking": True,
            "ascenseur": False,
            "terrasse": True,
        }
    )
    assert float(large_villa["estimated_price_mad"]) > float(small_apt["estimated_price_mad"])

    # Surface monotonicity ceteris paribus
    p100 = PredictionService.predict(
        {
            "ville": "Rabat",
            "quartier": ml_registry.artifacts["quartiers_par_ville"]["Rabat"][0],
            "type_bien": "Appartement",
            "standing": "Moyen",
            "superficie": 100,
            "nb_chambres": 3,
            "nb_salles_bain": 2,
            "etage": 2,
            "parking": True,
            "ascenseur": False,
            "terrasse": False,
        }
    )
    p180 = PredictionService.predict(
        {
            "ville": "Rabat",
            "quartier": ml_registry.artifacts["quartiers_par_ville"]["Rabat"][0],
            "type_bien": "Appartement",
            "standing": "Moyen",
            "superficie": 180,
            "nb_chambres": 3,
            "nb_salles_bain": 2,
            "etage": 2,
            "parking": True,
            "ascenseur": False,
            "terrasse": False,
        }
    )
    assert float(p180["estimated_price_mad"]) > float(p100["estimated_price_mad"])


def test_prediction_validation_and_market_analytics(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "market@example.ma", "password": "Password123!", "full_name": "Market User"},
    )
    token = reg.json()["access_token"]

    # Invalid city/neighborhood combination rejected with 422
    bad_pred = client.post(
        "/api/v1/predictions",
        json={
            "ville": "Casablanca",
            "quartier": "Agdal",  # Rabat neighborhood, not Casablanca
            "type_bien": "Appartement",
            "standing": "Moyen",
            "superficie": 90,
            "nb_chambres": 2,
            "nb_salles_bain": 1,
            "etage": 2,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_pred.status_code == 422

    # Market public coverage returns real 36,973 rows
    cov = client.get("/api/v1/market/public-coverage")
    assert cov.status_code == 200
    assert cov.json()["dataset_rows"] == 36973

    # Filtered market analytics
    mkt = client.get(
        "/api/v1/market/analytics?ville=Casablanca&annee=2025",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert mkt.status_code == 200
    data = mkt.json()
    assert data["filtered_listings"] > 0
    assert data["filtered_listings"] < 36973
    assert "historical property listing" in data["data_disclaimer"].lower()
