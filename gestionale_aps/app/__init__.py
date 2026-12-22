from flask import Flask, jsonify, render_template # Aggiunto jsonify per un eventuale root endpoint
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from config import Config
import os # Aggiunto os che era usato ma non importato in modo esplicito in __init__

db = SQLAlchemy()
migrate = Migrate()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from app.routes.routes_soci import bp_soci
    from app.routes.routes_auth import bp_auth
    app.register_blueprint(bp_auth)
    app.register_blueprint(bp_soci, url_prefix='/api/soci') # Registrato con il prefisso corretto

    # Crea la cartella data se non esiste
    # Assicurati che data_dir sia definito correttamente rispetto alla posizione di __init__.py
    # __file__ si riferisce a init.py, quindi dirname(__file__) è la cartella 'app'
    # per arrivare a 'gestionale_aps/data' dobbiamo salire di un livello
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    data_dir = os.path.join(base_dir, 'data')
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)

    # Registra tutti i modelli prima di creare le tabelle
    from app.models import amministratore, rendicontazione, socio

    with app.app_context():
        db.create_all()

    @app.route('/api/health') # Endpoint di health check
    def health_check():
        return jsonify({'status': 'ok'}), 200

    @app.route('/')
    def app_index():
        return render_template("index.html")

    return app
