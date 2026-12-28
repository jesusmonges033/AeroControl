"""Pruebas destructivas SOLO sobre una base independiente cuyo nombre termine en _test."""
import os
import re
import sys
from pathlib import Path
import pytest
from sqlalchemy.engine import make_url
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
from app.extensions import db
from app.seed import seed_demo

@pytest.fixture(scope='session')
def app():
    uri = os.environ.get('TEST_DATABASE_URL')
    if not uri:
        pytest.skip('Configure TEST_DATABASE_URL: PostgreSQL separado con nombre terminado en _test.')
    if not (make_url(uri).database or '').endswith('_test'):
        pytest.fail('Protección: la base de pruebas debe terminar en _test.')
    os.environ.update(DEMO_ADMIN_PASSWORD='DemoAero2026!',DEMO_OPERATOR_PASSWORD='DemoOpera2026!',DEMO_READER_PASSWORD='DemoConsulta2026!')
    return create_app({'TESTING':True,'SECRET_KEY':'test-key-'*8,'SQLALCHEMY_DATABASE_URI':uri})

@pytest.fixture(autouse=True)
def database(app):
    with app.app_context():
        db.drop_all(); db.create_all(); seed_demo()
    yield
    with app.app_context():
        db.session.remove(); db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def post(client, url, data=None):
    page = client.get('/login')
    if b'name="csrf_token"' not in page.data:
        page = client.get('/')
    token = re.search(rb'name="csrf_token" value="([^"]+)"',page.data).group(1).decode()
    return client.post(url,data=dict(data or {},csrf_token=token),follow_redirects=True)

def login(client, username='admin', password='DemoAero2026!'):
    return post(client,'/login',dict(username=username,password=password))

@pytest.fixture
def admin(client):
    assert login(client).status_code == 200
    return client
