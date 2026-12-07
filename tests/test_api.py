"""Tests d'intégration de l'API REST /api/tasks."""
import pytest


def create(client, title="Tâche", **extra):
    """Petit outil : crée une tâche via l'API et renvoie la réponse."""
    return client.post("/api/tasks", json={"title": title, **extra})


# ------------------------------------------------------------ GET /api/tasks

def test_list_tasks_empty(client):
    response = client.get("/api/tasks")
    assert response.status_code == 200
    assert response.get_json() == []


def test_list_tasks_populated_and_sorted(client):
    create(client, "Première")
    create(client, "Deuxième")
    response = client.get("/api/tasks")
    assert response.status_code == 200
    data = response.get_json()
    assert [task["title"] for task in data] == ["Première", "Deuxième"]
    assert data[0]["id"] < data[1]["id"]


# ----------------------------------------------------------- POST /api/tasks

def test_create_task_returns_201_and_todo_status(client):
    response = create(client, "Ma tâche", description="desc")
    assert response.status_code == 201
    data = response.get_json()
    assert data["title"] == "Ma tâche"
    assert data["description"] == "desc"
    assert data["status"] == "todo"
    assert set(data) == {"id", "title", "description", "status", "created_at"}


def test_create_task_without_description(client):
    response = create(client, "Ma tâche")
    assert response.status_code == 201
    assert response.get_json()["description"] == ""


def test_create_task_without_body_returns_400(client):
    response = client.post("/api/tasks")
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_task_invalid_json_returns_400(client):
    response = client.post(
        "/api/tasks", data="ceci n'est pas du json", content_type="application/json"
    )
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_task_json_list_returns_400(client):
    response = client.post("/api/tasks", json=["a", "b"])
    assert response.status_code == 400
    assert "error" in response.get_json()


@pytest.mark.parametrize("bad_title", [None, 123, "", "   ", "a" * 201])
def test_create_task_invalid_title_returns_400(client, bad_title):
    response = client.post("/api/tasks", json={"title": bad_title})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_task_missing_title_returns_400(client):
    response = client.post("/api/tasks", json={"description": "sans titre"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_task_invalid_description_returns_400(client):
    response = client.post("/api/tasks", json={"title": "Titre", "description": 123})
    assert response.status_code == 400
    assert "error" in response.get_json()


# ------------------------------------------------------ GET /api/tasks/<id>

def test_get_task_existing(client):
    task_id = create(client, "Ma tâche").get_json()["id"]
    response = client.get(f"/api/tasks/{task_id}")
    assert response.status_code == 200
    assert response.get_json()["title"] == "Ma tâche"


def test_get_task_unknown_returns_404(client):
    response = client.get("/api/tasks/999")
    assert response.status_code == 404
    assert "error" in response.get_json()


# ------------------------------------------------------ PUT /api/tasks/<id>

def test_update_task_partial(client):
    task_id = create(client, "Ancien", description="desc").get_json()["id"]
    response = client.put(f"/api/tasks/{task_id}", json={"status": "done"})
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "done"
    assert data["title"] == "Ancien"
    assert data["description"] == "desc"


def test_update_task_ignores_unknown_keys(client):
    task_id = create(client, "Ancien").get_json()["id"]
    response = client.put(
        f"/api/tasks/{task_id}", json={"title": "Nouveau", "id": 999}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["title"] == "Nouveau"
    assert data["id"] == task_id


def test_update_task_invalid_status_returns_400(client):
    task_id = create(client).get_json()["id"]
    response = client.put(f"/api/tasks/{task_id}", json={"status": "foo"})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_update_task_empty_object_returns_400(client):
    task_id = create(client).get_json()["id"]
    response = client.put(f"/api/tasks/{task_id}", json={})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_update_task_only_unknown_keys_returns_400(client):
    task_id = create(client).get_json()["id"]
    response = client.put(f"/api/tasks/{task_id}", json={"id": 999})
    assert response.status_code == 400


def test_update_task_without_body_returns_400(client):
    task_id = create(client).get_json()["id"]
    response = client.put(f"/api/tasks/{task_id}")
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_update_task_unknown_returns_404(client):
    response = client.put("/api/tasks/999", json={"title": "Nouveau"})
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_update_task_no_partial_write_on_error(client):
    task_id = create(client, "Original").get_json()["id"]
    response = client.put(
        f"/api/tasks/{task_id}", json={"title": "Changé", "status": "foo"}
    )
    assert response.status_code == 400
    assert client.get(f"/api/tasks/{task_id}").get_json()["title"] == "Original"


# --------------------------------------------------- DELETE /api/tasks/<id>

def test_delete_task_returns_204_with_empty_body(client):
    task_id = create(client).get_json()["id"]
    response = client.delete(f"/api/tasks/{task_id}")
    assert response.status_code == 204
    assert response.data == b""


def test_delete_task_twice_returns_404(client):
    task_id = create(client).get_json()["id"]
    client.delete(f"/api/tasks/{task_id}")
    response = client.delete(f"/api/tasks/{task_id}")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_delete_task_unknown_returns_404(client):
    response = client.delete("/api/tasks/999")
    assert response.status_code == 404
