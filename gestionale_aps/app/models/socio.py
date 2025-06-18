from app import db
from datetime import datetime

class Socio(db.Model):
    __tablename__ = 'soci' # Nome esplicito della tabella

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nome = db.Column(db.String(100), nullable=False)
    cognome = db.Column(db.String(100), nullable=False)
    data_nascita = db.Column(db.Date, nullable=True)
    codice_fiscale = db.Column(db.String(16), unique=True, nullable=True) # CF può essere nullo se non fornito subito
    indirizzo = db.Column(db.String(200), nullable=True)
    citta = db.Column(db.String(100), nullable=True)
    cap = db.Column(db.String(5), nullable=True)
    provincia = db.Column(db.String(2), nullable=True) # Sigla provincia
    telefono = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=True) # Email può essere nulla ma se presente deve essere unica
    data_iscrizione = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    attivo = db.Column(db.Boolean, default=True, nullable=False)
    note = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<Socio {self.nome} {self.cognome}>'

    def to_dict(self):
        return {
            'id': self.id,
            'nome': self.nome,
            'cognome': self.cognome,
            'data_nascita': self.data_nascita.isoformat() if self.data_nascita else None,
            'codice_fiscale': self.codice_fiscale,
            'indirizzo': self.indirizzo,
            'citta': self.citta,
            'cap': self.cap,
            'provincia': self.provincia,
            'telefono': self.telefono,
            'email': self.email,
            'data_iscrizione': self.data_iscrizione.isoformat() if self.data_iscrizione else None,
            'attivo': self.attivo,
            'note': self.note
        }
