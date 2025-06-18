from flask import Blueprint, request, jsonify, send_file, render_template
from app import db
from app.models.socio import Socio
from datetime import datetime
from openpyxl import Workbook
from openpyxl.writer.excel import save_virtual_workbook
import io

bp_soci = Blueprint('soci', __name__, url_prefix='/api/soci') # Aggiunto /api come prefisso generale per le api

@bp_soci.route('', methods=['POST'])
def crea_socio():
    data = request.get_json()
    if not data:
        return jsonify({'errore': 'Nessun dato fornito'}), 400

    # Validazione di base (campi obbligatori)
    campi_obbligatori = ['nome', 'cognome']
    for campo in campi_obbligatori:
        if campo not in data or not data[campo]:
            return jsonify({'errore': f'Il campo {campo} è obbligatorio'}), 400

    try:
        nuovo_socio = Socio(
            nome=data['nome'],
            cognome=data['cognome'],
            data_nascita=datetime.strptime(data['data_nascita'], '%Y-%m-%d').date() if data.get('data_nascita') else None,
            codice_fiscale=data.get('codice_fiscale'),
            indirizzo=data.get('indirizzo'),
            citta=data.get('citta'),
            cap=data.get('cap'),
            provincia=data.get('provincia'),
            telefono=data.get('telefono'),
            email=data.get('email'),
            data_iscrizione=datetime.strptime(data['data_iscrizione'], '%Y-%m-%d').date() if data.get('data_iscrizione') else datetime.utcnow().date(),
            note=data.get('note')
            # 'attivo' è True di default
        )
        db.session.add(nuovo_socio)
        db.session.commit()
        return jsonify(nuovo_socio.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'errore': str(e)}), 500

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

        # Salva il workbook in un buffer di byte in memoria
        virtual_workbook = io.BytesIO(save_virtual_workbook(wb))

        return send_file(
            virtual_workbook,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name='elenco_soci_attivi.xlsx' # Corretto il nome del parametro
        )

    except Exception as e:
        # Log dell'errore lato server per debug
        print(f"Errore durante l'esportazione Excel: {e}")
        return jsonify({'errore': f'Si è verificato un errore durante la generazione del file Excel: {str(e)}'}), 500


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
    data = request.get_json()
    if not data:
        return jsonify({'errore': 'Nessun dato fornito'}), 400

    try:
        socio.nome = data.get('nome', socio.nome)
        socio.cognome = data.get('cognome', socio.cognome)
        if data.get('data_nascita'):
            socio.data_nascita = datetime.strptime(data['data_nascita'], '%Y-%m-%d').date()
        socio.codice_fiscale = data.get('codice_fiscale', socio.codice_fiscale)
        socio.indirizzo = data.get('indirizzo', socio.indirizzo)
        socio.citta = data.get('citta', socio.citta)
        socio.cap = data.get('cap', socio.cap)
        socio.provincia = data.get('provincia', socio.provincia)
        socio.telefono = data.get('telefono', socio.telefono)
        socio.email = data.get('email', socio.email)
        if data.get('data_iscrizione'):
            socio.data_iscrizione = datetime.strptime(data['data_iscrizione'], '%Y-%m-%d').date()
        socio.attivo = data.get('attivo', socio.attivo) # Permette di aggiornare anche lo stato attivo
        socio.note = data.get('note', socio.note)

        db.session.commit()
        return jsonify(socio.to_dict()), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'errore': str(e)}), 500

@bp_soci.route('/<int:id_socio>', methods=['DELETE'])
def delete_socio(id_socio):
    socio = Socio.query.get_or_404(id_socio)
    try:
        socio.attivo = False # Archiviazione logica
        db.session.commit()
        return jsonify({'messaggio': 'Socio archiviato con successo'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'errore': str(e)}), 500
