from django.test import Client


def test_health_reveals_no_version_and_no_configuration(prod_client: Client) -> None:
    response = prod_client.get("/api/v1/health", secure=True)

    assert response.json() == {"status": "ok"}
    assert not {"Server", "X-Powered-By", "Via"} & set(response.headers)


def test_health_ignores_attempts_to_change_state(prod_client: Client) -> None:
    response = prod_client.post("/api/v1/health", secure=True)

    assert response.status_code in {403, 405}


def test_container_probe_reaches_health_without_https(prod_client: Client) -> None:
    response = prod_client.get("/api/v1/health")

    assert response.status_code == 200
