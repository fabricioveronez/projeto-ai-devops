import datetime
from contextlib import contextmanager

import pytest
from flask import Flask
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from models.event import Base
from models.event import Event as EventModel
from routers import api_router


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    @contextmanager
    def get_test_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(api_router, "get_db", get_test_db)

    with get_test_db() as db:
        db.add(
            EventModel(
                title="Meetup DevOps",
                description="Kubernetes na prática",
                date=datetime.datetime(2026, 12, 20, 19, 0),
                location="São Paulo",
                edit_token="token-existente",
            )
        )
        db.commit()

    app = Flask(__name__)
    app.register_blueprint(api_router.bp, url_prefix="/api/events")
    return app.test_client()


def test_listar_eventos_com_evento_cadastrado(client):
    response = client.get("/api/events/?limit=1")

    assert response.status_code == 200
    eventos = response.get_json()
    assert len(eventos) == 1
    assert eventos[0]["title"] == "Meetup DevOps"
    assert eventos[0]["date"] == "2026-12-20T19:00:00"
    assert eventos[0]["technologies"] == []


def test_buscar_evento_por_token(client):
    response = client.get("/api/events/by-token/token-existente")

    assert response.status_code == 200
    assert response.get_json()["location"] == "São Paulo"


def test_criar_evento(client):
    response = client.post(
        "/api/events/",
        json={
            "title": "Workshop CI/CD",
            "date": "2027-01-10T18:30:00",
            "location": "Online",
        },
    )

    assert response.status_code == 200
    criado = response.get_json()
    assert criado["title"] == "Workshop CI/CD"
    assert criado["edit_token"]


def test_atualizar_evento(client):
    response = client.put(
        "/api/events/by-token/token-existente",
        json={
            "title": "Meetup DevOps (atualizado)",
            "date": "2026-12-21T19:00:00",
            "location": "Rio de Janeiro",
        },
    )

    assert response.status_code == 200
    assert response.get_json()["title"] == "Meetup DevOps (atualizado)"
