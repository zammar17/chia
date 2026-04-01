"""
Tests for all API endpoints.
Run: pytest tests/ -v --cov=app --cov-report=term-missing
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.session import Base, get_db
from app.models.user import User, UserRole
from app.models.article import Article
from app.core.security import hash_password

SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin_user(db):
    user = User(
        username="admin",
        email="admin@test.com",
        hashed_password=hash_password("admin123"),
        role=UserRole.admin,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def editor_user(db):
    user = User(
        username="editor",
        email="editor@test.com",
        hashed_password=hash_password("editor123"),
        role=UserRole.editor,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def regular_user(db):
    user = User(
        username="user1",
        email="user1@test.com",
        hashed_password=hash_password("user123"),
        role=UserRole.user,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_token(client, username, password):
    resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


# ─── Health ───────────────────────────────────────────────────────────────────

class TestHealth:
    def test_health_check(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


# ─── Auth ─────────────────────────────────────────────────────────────────────

class TestAuth:
    def test_login_success(self, client, admin_user):
        resp = client.post("/api/v1/auth/login", data={"username": "admin", "password": "admin123"})
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    def test_login_wrong_password(self, client, admin_user):
        resp = client.post("/api/v1/auth/login", data={"username": "admin", "password": "wrong"})
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/v1/auth/login", data={"username": "nobody", "password": "x"})
        assert resp.status_code == 401

    def test_protected_endpoint_no_token(self, client):
        resp = client.get("/api/v1/users/")
        assert resp.status_code == 401


# ─── Users ────────────────────────────────────────────────────────────────────

class TestUsers:
    def test_list_users(self, client, admin_user):
        token = get_token(client, "admin", "admin123")
        resp = client.get("/api/v1/users/", headers=auth_headers(token))
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_get_user_by_id(self, client, admin_user):
        token = get_token(client, "admin", "admin123")
        resp = client.get(f"/api/v1/users/{admin_user.id}", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["username"] == "admin"

    def test_get_user_not_found(self, client, admin_user):
        token = get_token(client, "admin", "admin123")
        resp = client.get("/api/v1/users/9999", headers=auth_headers(token))
        assert resp.status_code == 404

    def test_create_user_as_admin(self, client, admin_user):
        token = get_token(client, "admin", "admin123")
        resp = client.post(
            "/api/v1/users/",
            json={"username": "newuser", "email": "new@test.com", "password": "pass123", "role": "user"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 201
        assert resp.json()["username"] == "newuser"

    def test_create_user_duplicate_username(self, client, admin_user):
        token = get_token(client, "admin", "admin123")
        client.post(
            "/api/v1/users/",
            json={"username": "dup", "email": "dup@test.com", "password": "pass123", "role": "user"},
            headers=auth_headers(token),
        )
        resp = client.post(
            "/api/v1/users/",
            json={"username": "dup", "email": "dup2@test.com", "password": "pass123", "role": "user"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 400

    def test_create_user_as_regular_user_forbidden(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        resp = client.post(
            "/api/v1/users/",
            json={"username": "x", "email": "x@test.com", "password": "pass123", "role": "user"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 403

    def test_update_user_as_admin(self, client, admin_user, regular_user):
        token = get_token(client, "admin", "admin123")
        resp = client.put(
            f"/api/v1/users/{regular_user.id}",
            json={"is_active": False},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["is_active"] is False

    def test_delete_user_as_admin(self, client, admin_user, regular_user):
        token = get_token(client, "admin", "admin123")
        resp = client.delete(f"/api/v1/users/{regular_user.id}", headers=auth_headers(token))
        assert resp.status_code == 204

    def test_delete_self_forbidden(self, client, admin_user):
        token = get_token(client, "admin", "admin123")
        resp = client.delete(f"/api/v1/users/{admin_user.id}", headers=auth_headers(token))
        assert resp.status_code == 400

    def test_search_users(self, client, admin_user, regular_user):
        token = get_token(client, "admin", "admin123")
        resp = client.get("/api/v1/users/?search=user1", headers=auth_headers(token))
        assert resp.status_code == 200
        assert any(u["username"] == "user1" for u in resp.json())

    def test_list_users_pagination(self, client, admin_user):
        token = get_token(client, "admin", "admin123")
        resp = client.get("/api/v1/users/?limit=1&offset=0", headers=auth_headers(token))
        assert resp.status_code == 200
        assert len(resp.json()) <= 1


# ─── Articles ─────────────────────────────────────────────────────────────────

class TestArticles:
    def _create_article(self, client, token, title="Test Article", content="Test content"):
        resp = client.post(
            "/api/v1/articles/",
            json={"title": title, "content": content},
            headers=auth_headers(token),
        )
        return resp

    def test_create_article(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        resp = self._create_article(client, token)
        assert resp.status_code == 201
        assert resp.json()["title"] == "Test Article"

    def test_list_articles(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        self._create_article(client, token)
        resp = client.get("/api/v1/articles/", headers=auth_headers(token))
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_get_article_by_id(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        created = self._create_article(client, token).json()
        resp = client.get(f"/api/v1/articles/{created['id']}", headers=auth_headers(token))
        assert resp.status_code == 200

    def test_get_article_not_found(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        resp = client.get("/api/v1/articles/9999", headers=auth_headers(token))
        assert resp.status_code == 404

    def test_update_own_article(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        article = self._create_article(client, token).json()
        resp = client.put(
            f"/api/v1/articles/{article['id']}",
            json={"title": "Updated"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated"

    def test_update_other_user_article_forbidden(self, client, admin_user, regular_user):
        admin_token = get_token(client, "admin", "admin123")
        user_token = get_token(client, "user1", "user123")
        article = self._create_article(client, admin_token, title="Admin article").json()
        resp = client.put(
            f"/api/v1/articles/{article['id']}",
            json={"title": "Stolen"},
            headers=auth_headers(user_token),
        )
        assert resp.status_code == 403

    def test_editor_can_update_any_article(self, client, admin_user, editor_user):
        admin_token = get_token(client, "admin", "admin123")
        editor_token = get_token(client, "editor", "editor123")
        article = self._create_article(client, admin_token, title="Admin's article").json()
        resp = client.put(
            f"/api/v1/articles/{article['id']}",
            json={"title": "Editor updated"},
            headers=auth_headers(editor_token),
        )
        assert resp.status_code == 200

    def test_delete_own_article(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        article = self._create_article(client, token).json()
        resp = client.delete(f"/api/v1/articles/{article['id']}", headers=auth_headers(token))
        assert resp.status_code == 204

    def test_editor_cannot_delete_article(self, client, admin_user, editor_user):
        admin_token = get_token(client, "admin", "admin123")
        editor_token = get_token(client, "editor", "editor123")
        article = self._create_article(client, admin_token).json()
        resp = client.delete(f"/api/v1/articles/{article['id']}", headers=auth_headers(editor_token))
        assert resp.status_code == 403

    def test_admin_can_delete_any_article(self, client, admin_user, regular_user):
        user_token = get_token(client, "user1", "user123")
        admin_token = get_token(client, "admin", "admin123")
        article = self._create_article(client, user_token).json()
        resp = client.delete(f"/api/v1/articles/{article['id']}", headers=auth_headers(admin_token))
        assert resp.status_code == 204

    def test_search_articles(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        self._create_article(client, token, title="Unique Search Title XYZ")
        resp = client.get("/api/v1/articles/?search=XYZ", headers=auth_headers(token))
        assert resp.status_code == 200
        assert any("XYZ" in a["title"] for a in resp.json())

    def test_articles_pagination(self, client, regular_user):
        token = get_token(client, "user1", "user123")
        for i in range(5):
            self._create_article(client, token, title=f"Article {i}")
        resp = client.get("/api/v1/articles/?limit=2&offset=0", headers=auth_headers(token))
        assert resp.status_code == 200
        assert len(resp.json()) == 2
