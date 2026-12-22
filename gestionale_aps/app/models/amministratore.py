import secrets

from werkzeug.security import generate_password_hash

from app import db


class Amministratore(db.Model):
    """L'unico account dell'applicazione: la tabella contiene al massimo una riga."""
    __tablename__ = 'amministratore'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    # Cambia insieme alla password, così le sessioni già aperte non sono più valide
    token_sessione = db.Column(db.String(64), nullable=False)

    @classmethod
    def corrente(cls):
        return db.session.get(cls, 1)

    @classmethod
    def imposta(cls, username, password):
        admin = cls.corrente()
        if admin is None:
            admin = cls(id=1)
            db.session.add(admin)
        admin.username = username
        admin.password_hash = generate_password_hash(password)
        admin.token_sessione = secrets.token_hex(32)
        db.session.commit()
