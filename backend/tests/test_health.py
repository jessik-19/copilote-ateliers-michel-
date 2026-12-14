def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    corps = response.json()
    assert corps["status"] == "ok"
    assert corps["referentiel_charge"] is True


def test_route_inconnue_format_erreur_stable(client):
    response = client.get("/nexiste-pas")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
