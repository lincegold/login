import io

import pytest
from openpyxl import load_workbook

from app import create_app
from app.models.amministratore import Amministratore
from config import Config

PASSWORD = 'password-di-prova'


@pytest.fixture
def app(tmp_path):
    class TestConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"

    return create_app(TestConfig)


@pytest.fixture
def anonimo(app):
    with app.app_context():
        Amministratore.imposta('admin', PASSWORD)
    return app.test_client()


@pytest.fixture
def client(anonimo):
    assert accedi(anonimo).status_code == 302
    return anonimo


def accedi(client, username='admin', password=PASSWORD):
    return client.post('/login', data={'username': username, 'password': password})


def crea(client, **campi):
    return client.post('/api/soci', json={'nome': 'Mario', 'cognome': 'Rossi', **campi})


def test_pagina_e_health(client):
    assert client.get('/').status_code == 200
    assert client.get('/api/health').get_json() == {'status': 'ok'}


def test_crea_e_cerca(client):
    r = crea(client, data_nascita='1990-01-15')
    assert r.status_code == 201
    assert r.get_json()['data_nascita'] == '1990-01-15'
    assert r.get_json()['data_iscrizione']
    assert len(client.get('/api/soci?nome=mar').get_json()) == 1
    assert client.get('/api/soci?nome=zzz').get_json() == []


@pytest.mark.parametrize('dati', [
    {}, [], {'nome': 'Mario'}, {'nome': ' ', 'cognome': 'Rossi'}, {'nome': 1, 'cognome': 'Rossi'},
    {'nome': 'Mario', 'cognome': 'Rossi', 'data_nascita': '15/01/1990'},
])
def test_dati_non_validi(client, dati):
    r = client.post('/api/soci', json=dati)
    assert r.status_code == 400
    assert r.get_json()['errore']


def test_duplicati(client):
    crea(client, email='a@example.com')
    r = crea(client, email='a@example.com')
    assert r.status_code == 409
    assert 'sqlite' not in r.get_data(as_text=True).lower()
    altro = crea(client, email='b@example.com').get_json()['id']
    assert client.put(f'/api/soci/{altro}', json={'email': 'a@example.com'}).status_code == 409


def test_campi_opzionali_vuoti_non_sono_duplicati(client):
    assert crea(client, email='').status_code == 201
    assert crea(client, email='').status_code == 201


def test_modifica(client):
    id_socio = crea(client, telefono='123').get_json()['id']
    url = f'/api/soci/{id_socio}'
    r = client.put(url, json={'nome': 'Luigi'})
    assert (r.get_json()['nome'], r.get_json()['telefono']) == ('Luigi', '123')
    assert client.put(url, json={'nome': ''}).status_code == 400
    assert client.put(url, json={'attivo': 'no'}).status_code == 400
    assert client.get(url).get_json()['nome'] == 'Luigi'
    assert client.put('/api/soci/99', json={'nome': 'X'}).status_code == 404


def test_archivia_e_riattiva(client):
    url = f"/api/soci/{crea(client).get_json()['id']}"
    assert client.delete(url).status_code == 200
    assert client.get('/api/soci').get_json() == []
    assert len(client.get('/api/soci?attivo=false').get_json()) == 1
    client.put(url, json={'attivo': True})
    assert len(client.get('/api/soci').get_json()) == 1


def test_excel_non_contiene_formule(client):
    crea(client, nome='=1+1')
    r = client.get('/api/soci/export/excel')
    assert r.status_code == 200
    cella = load_workbook(io.BytesIO(r.data)).active['A2']
    assert (cella.value, cella.data_type) == ('=1+1', 's')
