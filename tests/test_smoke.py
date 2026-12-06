"""Tests de fumée : vérifient que l'application démarre et répond."""


def test_index_page(client):
    """La page d'accueil répond 200 et contient le titre de l'application."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"Task Manager" in response.data


def test_health(client):
    """/health répond 200 avec la base accessible."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "db": "up"}


def test_metrics(client):
    """/metrics répond 200 et expose le gauge tasks_total."""
    response = client.get("/metrics")
    assert response.status_code == 200
    assert b"tasks_total" in response.data
