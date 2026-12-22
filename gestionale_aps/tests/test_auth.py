import pytest

from app.models.amministratore import Amministratore
from app.routes import routes_auth
from test_soci import PASSWORD, accedi, anonimo, app, client  # noqa: F401


def test_tutto_richiede_il_login(app, anonimo):
    for regola in app.url_map.iter_rules():
        if regola.endpoint in routes_auth.ENDPOINT_PUBBLICI:
            continue
        url = regola.rule.replace('<int:id_socio>', '1')
        for metodo in regola.methods - {'HEAD', 'OPTIONS'}:
            r = anonimo.open(url, method=metodo)
            assert r.status_code == (401 if url.startswith('/api/') else 302), (metodo, url)
    assert anonimo.get('/api/health').status_code == 200


@pytest.mark.parametrize('credenziali', [('admin', 'errata'), ('altro', PASSWORD), ('', ''), ('\u00e8', 'x')])
def test_credenziali_errate(anonimo, credenziali):
    assert accedi(anonimo, *credenziali).status_code == 401
    assert anonimo.get('/api/soci').status_code == 401


def test_login_e_logout(client):
    r = client.get('/api/soci')
    assert r.status_code == 200
    assert r.headers['Cache-Control'] == 'no-store'
    client.post('/logout')
    assert client.get('/api/soci').status_code == 401


def test_blocco_dopo_troppi_tentativi(anonimo, monkeypatch):
    for _ in range(routes_auth.MAX_TENTATIVI):
        assert accedi(anonimo, password='errata').status_code == 401
    assert accedi(anonimo).status_code == 429
    monkeypatch.setattr(routes_auth, 'SECONDI_BLOCCO', 0)
    assert accedi(anonimo).status_code == 302


def test_cambio_password_chiude_le_sessioni(app, client):
    r = app.test_cli_runner().invoke(args=['imposta-admin'], input='admin\nnuova-password-1\nnuova-password-1\n')
    assert r.exit_code == 0, r.output
    assert client.get('/api/soci').status_code == 401
    assert accedi(client).status_code == 401
    assert accedi(client, password='nuova-password-1').status_code == 302
    with app.app_context():
        assert Amministratore.query.count() == 1
        assert 'nuova-password-1' not in Amministratore.corrente().password_hash


def test_password_troppo_corta(app):
    r = app.test_cli_runner().invoke(args=['imposta-admin'], input='admin\ncorta\ncorta\n')
    assert r.exit_code != 0


def test_senza_amministratore_nessuno_accede(app):
    c = app.test_client()
    assert 'imposta-admin' in c.get('/login').get_data(as_text=True)
    accedi(c)
    assert c.get('/api/soci').status_code == 401
