from flask import Blueprint, current_app, request, jsonify, send_file, render_template
from app import db
from app.models.socio import Socio
from datetime import datetime
from openpyxl import Workbook
from sqlalchemy.exc import IntegrityError
import io

bp_soci = Blueprint('soci', __name__, url_prefix='/api/soci') # Aggiunto /api come prefisso generale per le api

CAMPI_OBBLIGATORI = ('nome', 'cognome')
CAMPI_TESTO = CAMPI_OBBLIGATORI + (
    'codice_fiscale', 'indirizzo', 'citta', 'cap', 'provincia', 'telefono', 'email', 'note'
)
CAMPI_DATA = ('data_nascita', 'data_iscrizione')


class DatiNonValidi(ValueError):
    """Dati della richiesta non validi: il messaggio è mostrato all'utente."""


@bp_soci.errorhandler(DatiNonValidi)
def gestisci_dati_non_validi(errore):
    return jsonify({'errore': str(errore)}), 400


def leggi_dati():
    """Restituisce i soli campi presenti nella richiesta, validati e convertiti."""
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        raise DatiNonValidi('Nessun dato fornito')

    valori = {}
    for campo in CAMPI_TESTO:
        if campo not in data:
            continue
        valore = data[campo]
        if valore is not None and not isinstance(valore, str):
            raise DatiNonValidi(f'Il campo {campo} deve essere un testo')
        # Le stringhe vuote diventano NULL, così non violano i vincoli di unicità
        valori[campo] = (valore or '').strip() or None
        if campo in CAMPI_OBBLIGATORI and valori[campo] is None:
            raise DatiNonValidi(f'Il campo {campo} è obbligatorio')

    for campo in CAMPI_DATA:
        if not data.get(campo):
            continue
        try:
            valori[campo] = datetime.strptime(data[campo], '%Y-%m-%d').date()
        except (TypeError, ValueError):
            raise DatiNonValidi(f'Il campo {campo} deve essere una data nel formato AAAA-MM-GG')

    return data, valori


def salva(socio, stato):
    """Salva il socio e restituisce la risposta, senza esporre dettagli del database."""
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'errore': 'Esiste già un socio con questa email o questo codice fiscale'}), 409
    except Exception:
        db.session.rollback()
        current_app.logger.exception('Errore durante il salvataggio del socio')
        return jsonify({'errore': 'Errore interno durante il salvataggio'}), 500
    return jsonify(socio.to_dict()), stato


@bp_soci.route('', methods=['POST'])
def crea_socio():
    _, valori = leggi_dati()
    for campo in CAMPI_OBBLIGATORI:
        if campo not in valori:
            raise DatiNonValidi(f'Il campo {campo} è obbligatorio')

    socio = Socio(**valori)
    db.session.add(socio)
    return salva(socio, 201)

@bp_soci.route('/export/excel', methods=['GET'])
def export_soci_excel():
    try:
        # Filtra solo i soci attivi
        soci_attivi = Socio.query.filter_by(attivo=True).order_by(Socio.cognome, Socio.nome).all()

        wb = Workbook()
        ws = wb.active
        ws.title = "Elenco Soci Attivi"

        # Intestazioni delle colonne
        headers = ["Nome", "Cognome", "Codice Fiscale", "Email", "Telefono", "Data Iscrizione"]
        ws.append(headers)

        # Popola il foglio con i dati dei soci
        for socio in soci_attivi:
            data_iscrizione_str = socio.data_iscrizione.strftime('%Y-%m-%d') if socio.data_iscrizione else ''
            row = [
                socio.nome,
                socio.cognome,
                socio.codice_fiscale if socio.codice_fiscale else '',
                socio.email if socio.email else '',
                socio.telefono if socio.telefono else '',
                data_iscrizione_str
            ]
            ws.append(row)
            # Forza il tipo testo: un valore che inizia con "=" non deve diventare una formula
            for cella in ws[ws.max_row]:
                cella.data_type = 's'

        # Salva il workbook in un buffer di byte in memoria
        virtual_workbook = io.BytesIO()
        wb.save(virtual_workbook)
        virtual_workbook.seek(0)

        return send_file(
            virtual_workbook,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='elenco_soci_attivi.xlsx' # Corretto il nome del parametro
        )

    except Exception:
        current_app.logger.exception("Errore durante l'esportazione Excel")
        return jsonify({'errore': 'Si è verificato un errore durante la generazione del file Excel'}), 500


# Route per servire l interfaccia principale
@bp_soci.route('/', methods=['GET']) # Temporaneamente sotto /api/soci/ per semplicità
def index():
    return render_template("index.html")

@bp_soci.route('', methods=['GET'])
def get_soci():
    query = Socio.query

    # Filtri di ricerca
    nome_search = request.args.get('nome')
    cognome_search = request.args.get('cognome')
    codice_fiscale_search = request.args.get('codice_fiscale')
    attivo_filter = request.args.get('attivo') # Filtro per soci attivi/non attivi

    if nome_search:
        query = query.filter(Socio.nome.ilike(f'%{nome_search}%'))
    if cognome_search:
        query = query.filter(Socio.cognome.ilike(f'%{cognome_search}%'))
    if codice_fiscale_search:
        query = query.filter(Socio.codice_fiscale.ilike(f'%{codice_fiscale_search}%'))

    if attivo_filter is not None:
        if attivo_filter.lower() == 'true':
            query = query.filter(Socio.attivo == True)
        elif attivo_filter.lower() == 'false':
            query = query.filter(Socio.attivo == False)

    # Comportamento di default: se nessun filtro 'attivo' è specificato, mostra solo i soci attivi.
    # Modifica questa logica se vuoi mostrare tutti (attivi e non) di default.
    else:
        query = query.filter(Socio.attivo == True)

    soci = query.order_by(Socio.cognome, Socio.nome).all() # Aggiunto ordinamento
    return jsonify([socio.to_dict() for socio in soci]), 200

@bp_soci.route('/<int:id_socio>', methods=['GET'])
def get_socio(id_socio):
    socio = Socio.query.get_or_404(id_socio)
    return jsonify(socio.to_dict()), 200

@bp_soci.route('/<int:id_socio>', methods=['PUT'])
def update_socio(id_socio):
    socio = Socio.query.get_or_404(id_socio)
    data, valori = leggi_dati()
    if 'attivo' in data:
        if not isinstance(data['attivo'], bool):
            raise DatiNonValidi('Il campo attivo deve essere true o false')
        valori['attivo'] = data['attivo']

    for campo, valore in valori.items():
        setattr(socio, campo, valore)
    return salva(socio, 200)

@bp_soci.route('/<int:id_socio>', methods=['DELETE'])
def delete_socio(id_socio):
    socio = Socio.query.get_or_404(id_socio)
    try:
        socio.attivo = False # Archiviazione logica
        db.session.commit()
        return jsonify({'messaggio': 'Socio archiviato con successo'}), 200
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Errore durante l'archiviazione del socio")
        return jsonify({'errore': "Errore interno durante l'archiviazione"}), 500
