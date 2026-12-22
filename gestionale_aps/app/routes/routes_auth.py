import hmac
import time

import click
from flask import Blueprint, current_app, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.models.amministratore import Amministratore

bp_auth = Blueprint('auth', __name__, cli_group=None)

LUNGHEZZA_MINIMA = 12
MAX_TENTATIVI = 5
SECONDI_BLOCCO = 60
ENDPOINT_PUBBLICI = {'auth.login', 'static', 'health_check'}
# Verificato quando lo username è errato, così i tempi di risposta non lo rivelano
HASH_FITTIZIO = generate_password_hash('non-usata')


def accesso_effettuato():
    admin = Amministratore.corrente()
    token = session.get('token')
    return bool(admin and token and hmac.compare_digest(token, admin.token_sessione))


@bp_auth.before_app_request
def richiedi_login():
    if request.endpoint in ENDPOINT_PUBBLICI or accesso_effettuato():
        return None
    if request.path.startswith('/api/'):
        return jsonify({'errore': 'Accesso richiesto'}), 401
    return redirect(url_for('auth.login'))


@bp_auth.after_app_request
def non_salvare_in_cache(risposta):
    if request.endpoint != 'static':
        risposta.headers['Cache-Control'] = 'no-store'
    return risposta


@bp_auth.route('/login', methods=['GET', 'POST'])
def login():
    if accesso_effettuato():
        return redirect(url_for('app_index'))

    admin = Amministratore.corrente()
    if request.method == 'GET' or admin is None:
        return render_template('login.html', configurato=admin is not None)

    # Tentativi falliti per indirizzo IP, conservati in memoria: {ip: (numero, ultimo)}
    falliti = current_app.extensions.setdefault('login_falliti', {})
    adesso = time.monotonic()
    for ip in [ip for ip, (_, ultimo) in falliti.items() if adesso - ultimo >= SECONDI_BLOCCO]:
        del falliti[ip]
    numero = falliti.get(request.remote_addr, (0, 0))[0]
    if numero >= MAX_TENTATIVI:
        return render_template('login.html', configurato=True,
                               errore='Troppi tentativi. Riprova tra un minuto.'), 429

    username_ok = hmac.compare_digest(request.form.get('username', '').encode(), admin.username.encode())
    password_ok = check_password_hash(admin.password_hash if username_ok else HASH_FITTIZIO,
                                      request.form.get('password', ''))
    if not (username_ok and password_ok):
        falliti[request.remote_addr] = (numero + 1, adesso)
        return render_template('login.html', configurato=True, errore='Nome utente o password errati.'), 401

    falliti.pop(request.remote_addr, None)
    session.clear()
    session.permanent = True
    session['token'] = admin.token_sessione
    return redirect(url_for('app_index'))


@bp_auth.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('auth.login'))


@bp_auth.cli.command('imposta-admin')
@click.option('--username', prompt='Nome utente')
@click.password_option(prompt='Password', confirmation_prompt='Ripeti la password')
def imposta_admin(username, password):
    """Crea l'amministratore o ne sostituisce le credenziali."""
    username = username.strip()
    if not username:
        raise click.ClickException('Il nome utente è obbligatorio.')
    if len(password) < LUNGHEZZA_MINIMA:
        raise click.ClickException(f'La password deve avere almeno {LUNGHEZZA_MINIMA} caratteri.')
    Amministratore.imposta(username, password)
    click.echo('Credenziali salvate.')
