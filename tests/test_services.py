"""Tests unitaires de la couche métier (app/services.py)."""
import pytest

from app import services
from app.services import TaskNotFound, ValidationError


# ---------------------------------------------------------------- création

def test_create_task_with_description(app):
    with app.app_context():
        task = services.create_task("Ma tâche", "Une description")
        assert task.id is not None
        assert task.title == "Ma tâche"
        assert task.description == "Une description"
        assert task.status == "todo"


def test_create_task_without_description(app):
    with app.app_context():
        task = services.create_task("Ma tâche")
        assert task.description == ""


def test_create_task_none_description_becomes_empty(app):
    with app.app_context():
        task = services.create_task("Ma tâche", None)
        assert task.description == ""


def test_create_task_strips_title_and_description(app):
    with app.app_context():
        task = services.create_task("  Test  ", "  desc  ")
        assert task.title == "Test"
        assert task.description == "desc"


def test_create_task_title_of_200_characters_is_accepted(app):
    with app.app_context():
        task = services.create_task("a" * 200)
        assert len(task.title) == 200


@pytest.mark.parametrize("bad_title", [None, 123, "", "   ", "a" * 201])
def test_create_task_invalid_title(app, bad_title):
    with app.app_context():
        with pytest.raises(ValidationError):
            services.create_task(bad_title)


def test_create_task_invalid_description(app):
    with app.app_context():
        with pytest.raises(ValidationError):
            services.create_task("Titre", 123)


# ----------------------------------------------------------------- lecture

def test_list_tasks_empty(app):
    with app.app_context():
        assert services.list_tasks() == []


def test_list_tasks_sorted_by_id(app):
    with app.app_context():
        services.create_task("Première")
        services.create_task("Deuxième")
        services.create_task("Troisième")
        tasks = services.list_tasks()
        ids = [task.id for task in tasks]
        assert ids == sorted(ids)
        assert [task.title for task in tasks] == ["Première", "Deuxième", "Troisième"]


def test_get_task_existing(app):
    with app.app_context():
        created = services.create_task("Ma tâche")
        found = services.get_task(created.id)
        assert found.title == "Ma tâche"


def test_get_task_unknown_raises(app):
    with app.app_context():
        with pytest.raises(TaskNotFound):
            services.get_task(999)


# ------------------------------------------------------------- mise à jour

def test_update_task_title_only(app):
    with app.app_context():
        task = services.create_task("Ancien", "desc")
        updated = services.update_task(task.id, title="Nouveau")
        assert updated.title == "Nouveau"
        assert updated.description == "desc"
        assert updated.status == "todo"


def test_update_task_description_only(app):
    with app.app_context():
        task = services.create_task("Titre", "ancienne")
        updated = services.update_task(task.id, description="nouvelle")
        assert updated.description == "nouvelle"
        assert updated.title == "Titre"


def test_update_task_status_only(app):
    with app.app_context():
        task = services.create_task("Titre")
        updated = services.update_task(task.id, status="in_progress")
        assert updated.status == "in_progress"
        assert updated.title == "Titre"


def test_update_task_ignores_unknown_keys(app):
    with app.app_context():
        task = services.create_task("Titre")
        original_id = task.id
        updated = services.update_task(task.id, title="Nouveau", id=999, created_at="x")
        assert updated.title == "Nouveau"
        assert updated.id == original_id


def test_update_task_only_unknown_keys_raises(app):
    with app.app_context():
        task = services.create_task("Titre")
        with pytest.raises(ValidationError):
            services.update_task(task.id, id=999)


def test_update_task_no_fields_raises(app):
    with app.app_context():
        task = services.create_task("Titre")
        with pytest.raises(ValidationError):
            services.update_task(task.id)


def test_update_task_invalid_status_raises(app):
    with app.app_context():
        task = services.create_task("Titre")
        with pytest.raises(ValidationError):
            services.update_task(task.id, status="foo")


def test_update_task_invalid_title_raises(app):
    with app.app_context():
        task = services.create_task("Titre")
        with pytest.raises(ValidationError):
            services.update_task(task.id, title="   ")


def test_update_task_invalid_description_raises(app):
    with app.app_context():
        task = services.create_task("Titre")
        with pytest.raises(ValidationError):
            services.update_task(task.id, description=123)


def test_update_task_unknown_id_raises(app):
    with app.app_context():
        with pytest.raises(TaskNotFound):
            services.update_task(999, title="Nouveau")


def test_update_task_no_partial_write_on_error(app):
    """Un titre valide + un statut invalide : rien ne doit être modifié."""
    with app.app_context():
        task = services.create_task("Original")
        with pytest.raises(ValidationError):
            services.update_task(task.id, title="Changé", status="foo")
        unchanged = services.get_task(task.id)
        assert unchanged.title == "Original"
        assert unchanged.status == "todo"


# ------------------------------------------------------------- suppression

def test_delete_task(app):
    with app.app_context():
        task = services.create_task("À supprimer")
        services.delete_task(task.id)
        with pytest.raises(TaskNotFound):
            services.get_task(task.id)


def test_delete_task_unknown_id_raises(app):
    with app.app_context():
        with pytest.raises(TaskNotFound):
            services.delete_task(999)


# ---------------------------------------------------------------- modèle

def test_task_to_dict(app):
    with app.app_context():
        task = services.create_task("Titre", "desc")
        data = task.to_dict()
        assert set(data) == {"id", "title", "description", "status", "created_at"}
        assert data["title"] == "Titre"
        assert data["status"] == "todo"
        assert data["created_at"].endswith("+00:00")
