from app import db
from datetime import datetime

class Rendicontazione(db.Model):
    __tablename__ = 'rendicontazione' # Nome esplicito della tabella

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    data = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    descrizione = db.Column(db.String(255), nullable=False)
    entrata = db.Column(db.Numeric(10, 2), nullable=True) # Adatto per importi monetari
    uscita = db.Column(db.Numeric(10, 2), nullable=True)  # Adatto per importi monetari
    anno_fiscale = db.Column(db.Integer, nullable=False)
    id_socio = db.Column(db.Integer, db.ForeignKey('soci.id'), nullable=True) # Chiave esterna opzionale

    socio = db.relationship('Socio', backref=db.backref('rendicontazioni', lazy=True))

    def __repr__(self):
        return f'<Rendicontazione {self.id} - {self.descrizione[:30]}>'

    def to_dict(self):
        return {
            'id': self.id,
            'data': self.data.isoformat() if self.data else None,
            'descrizione': self.descrizione,
            'entrata': str(self.entrata) if self.entrata is not None else None, # Converti Decimal in stringa per JSON
            'uscita': str(self.uscita) if self.uscita is not None else None,   # Converti Decimal in stringa per JSON
            'anno_fiscale': self.anno_fiscale,
            'id_socio': self.id_socio,
            'socio_nome_cognome': f'{self.socio.nome} {self.socio.cognome}' if self.socio else None
        }
