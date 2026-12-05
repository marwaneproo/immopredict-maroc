def _register(client, email: str, password: str = "SecurePass123!", full_name: str = "Test User"):
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_register_login_verify_reset_and_profile(client):
    reg = _register(client, "sara@example.ma", full_name="Sara Benali")
    token = reg["access_token"]
    verify_tok = reg["dev_verification_token"]
    assert verify_tok

    # Verify email
    v_resp = client.post("/api/v1/auth/verify-email", json={"token": verify_tok})
    assert v_resp.status_code == 200
    assert v_resp.json()["is_verified"] is True

    # Profile read & update
    me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "sara@example.ma"

    patch_resp = client.patch(
        "/api/v1/auth/me",
        json={"full_name": "Sara Benali Updated", "company": "Atlas Realty"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["company"] == "Atlas Realty"

    # Wrong password rejected
    bad_login = client.post("/api/v1/auth/login", json={"email": "sara@example.ma", "password": "wrong"})
    assert bad_login.status_code == 401

    # Request password reset & confirm
    req_reset = client.post("/api/v1/auth/password-reset/request", json={"email": "sara@example.ma"})
    assert req_reset.status_code == 200
    reset_tok = req_reset.json()["dev_reset_token"]
    conf_reset = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_tok, "new_password": "NewSecurePassword456!"},
    )
    assert conf_reset.status_code == 200

    # Login with new password succeeds
    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sara@example.ma", "password": "NewSecurePassword456!"},
    )
    assert ok_login.status_code == 200
    assert ok_login.json()["user"]["email"] == "sara@example.ma"


def test_cookie_csrf_protection_and_cross_user_isolation(client):
    u1 = _register(client, "user1@example.ma", full_name="User One")
    u2 = _register(client, "user2@example.ma", full_name="User Two")

    # Create prediction as User One using Bearer auth
    pred_resp = client.post(
        "/api/v1/predictions",
        json={
            "ville": "Casablanca",
            "quartier": "Maarif",
            "type_bien": "Appartement",
            "standing": "Haut standing",
            "superficie": 110,
            "nb_chambres": 3,
            "nb_salles_bain": 2,
            "etage": 3,
            "parking": True,
            "ascenseur": True,
            "terrasse": False,
        },
        headers={"Authorization": f"Bearer {u1['access_token']}"},
    )
    assert pred_resp.status_code == 201, pred_resp.text
    pred_id = pred_resp.json()["id"]

    # User Two CANNOT read or delete User One's prediction
    get_other = client.get(
        f"/api/v1/predictions/{pred_id}",
        headers={"Authorization": f"Bearer {u2['access_token']}"},
    )
    assert get_other.status_code == 404

    del_other = client.delete(
        f"/api/v1/predictions/{pred_id}",
        headers={"Authorization": f"Bearer {u2['access_token']}"},
    )
    assert del_other.status_code == 404

    # Cookie-authenticated POST without CSRF token must fail with 403
    client.cookies.set("access_token", u1["access_token"])
    client.cookies.set("csrf_token", u1["csrf_token"])
    no_csrf_resp = client.post(
        "/api/v1/predictions/saved",
        json={"prediction_id": pred_id, "label": "Should fail without header"},
    )
    assert no_csrf_resp.status_code == 403

    # With matching X-CSRF-Token header it succeeds
    with_csrf_resp = client.post(
        "/api/v1/predictions/saved",
        json={"prediction_id": pred_id, "label": "Maarif Apt"},
        headers={"X-CSRF-Token": u1["csrf_token"]},
    )
    assert with_csrf_resp.status_code == 201
    client.cookies.clear()
