from app import create_app, db
# Importa i modelli qui per la creazione iniziale delle tabelle
from app.models.socio import Socio # Esempio, da decommentare quando il modello esisterà
from app.models.rendicontazione import Rendicontazione

app = create_app()

if __name__ == '__main__':
    # Per il debug in sviluppo: flask --app run run --debug
    app.run()
