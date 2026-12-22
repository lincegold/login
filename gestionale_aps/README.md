# Gestionale APS

Un'applicazione web semplice per la gestione di un'Associazione di Promozione Sociale (APS), sviluppata in Python con Flask.

## Funzionalità Attuali

*   **Gestione Anagrafica Soci:**
    *   Creazione, Lettura, Aggiornamento, Archiviazione (logica) dei soci.
    *   Ricerca soci per nome, cognome, codice fiscale.
    *   Filtro per soci attivi/non attivi.
    *   Esportazione elenco soci attivi in formato Excel (.xlsx).
*   **Accesso protetto:** un solo account amministratore; la sessione dura 8 ore.
*   **Backend API:** API RESTful per la gestione dei dati.
*   **Frontend Semplice:** Interfaccia web basilare per interagire con le funzionalità di gestione soci.
*   **Database:** Utilizzo di SQLite per la persistenza dei dati.
*   **Modello Dati:**
    *   Soci (anagrafica completa)
    *   Rendicontazione (schema iniziale per future implementazioni finanziarie)

## Prerequisiti

*   Python 3.9+
*   pip (Python package installer)

## Installazione

1.  **Clonare il repository (se applicabile) o scaricare i file del progetto.**
    ```bash
    # Esempio se fosse un repo git
    # git clone <url_del_repository>
    # cd gestionale_aps
    ```

2.  **Creare un ambiente virtuale (consigliato):**
    ```bash
    python -m venv venv
    ```
    Attivare l'ambiente virtuale:
    *   Su Windows:
        ```bash
        .\venv\Scripts\activate
        ```
    *   Su macOS/Linux:
        ```bash
        source venv/bin/activate
        ```

3.  **Installare le dipendenze:**
    Assicurarsi di essere nella directory principale del progetto (`gestionale_aps` che contiene `requirements.txt`).
    ```bash
    pip install -r requirements.txt
    ```
    Per eseguire anche i test: `pip install -r requirements-dev.txt`.

## Configurazione e Avvio

1.  **Inizializzazione del Database:**
    L'applicazione è configurata per creare automaticamente il database SQLite e le relative tabelle (`soci`, `rendicontazione`) al primo avvio, se non esistono già. Il file del database (`app.db`) verrà creato nella sottocartella `data/`.

    Per modifiche future allo schema del database, Flask-Migrate è stato incluso. I comandi tipici per gestire le migrazioni (da eseguire nella directory principale `gestionale_aps` dopo aver attivato l'ambiente virtuale e impostato `FLASK_APP=run.py`):
    *   Inizializzare le migrazioni (solo la prima volta):
        ```bash
        flask db init
        ```
    *   Creare una nuova migrazione dopo modifiche ai modelli:
        ```bash
        flask db migrate -m "Descrizione della modifica"
        ```
    *   Applicare la migrazione al database:
        ```bash
        flask db upgrade
        ```

2.  **Impostare l'amministratore:**
    ```bash
    flask --app run imposta-admin
    ```
    Il comando chiede nome utente e password (almeno 12 caratteri). Rieseguirlo per cambiare le credenziali o se la password è stata dimenticata: le sessioni aperte vengono chiuse.

3.  **Avviare l'applicazione Flask:**
    ```bash
    flask --app run run
    ```
    In sviluppo si può aggiungere `--debug`. Non usarlo mai su un server raggiungibile da altri.

    Per una chiave stabile tra i riavvii, impostare `SECRET_KEY` in un file `.env` (non versionato).

    Senza una chiave stabile, a ogni riavvio bisogna accedere di nuovo; con più processi è obbligatoria.

    Se l'app è raggiungibile da altri dispositivi, servirla in HTTPS e impostare `SESSION_COOKIE_SECURE=true` in `.env`.
    L'applicazione sarà accessibile all'indirizzo [http://127.0.0.1:5000/](http://127.0.0.1:5000/).

## Struttura del Progetto

```
gestionale_aps/
├── app/                    # Modulo principale dell'applicazione Flask
│   ├── models/             # Modelli SQLAlchemy (es. socio.py, rendicontazione.py)
│   ├── routes/             # Blueprints e definizioni delle route (es. routes_soci.py)
│   ├── static/             # File statici (CSS, JS, immagini)
│   │   └── style.css
│   ├── templates/          # Template HTML (es. index.html)
│   └── __init__.py         # Factory per l'applicazione Flask (create_app)
├── data/                   # Contiene il database SQLite (app.db) - creato al runtime
├── migrations/             # Cartella per le migrazioni Flask-Migrate (creata da 'flask db init')
├── tests/                  # Test (eseguire con `python -m pytest`)
├── .gitignore              # File ignorati da Git
├── config.py               # Configurazione dell'applicazione
├── requirements.txt        # Dipendenze Python
└── run.py                  # Script per avviare l'applicazione
```

## API Endpoints

Tutti gli endpoint relativi ai soci sono prefissati con `/api/soci` e richiedono l'accesso: senza una sessione valida rispondono `401`.

### Health Check

*   **GET `/api/health`**
    *   **Descrizione:** Verifica lo stato di salute dell'applicazione.
    *   **Risposta (200 OK):**
        ```json
        {
            "status": "ok"
        }
        ```

### Soci

*   **POST `/api/soci`**
    *   **Descrizione:** Crea un nuovo socio.
    *   **Request Body (JSON):**
        ```json
        {
            "nome": "Mario",
            "cognome": "Rossi",
            "data_nascita": "1990-01-15" // YYYY-MM-DD (opzionale)
            "codice_fiscale": "RSSMRA90A15L219X", // (opzionale, unico)
            "indirizzo": "Via Roma 1", // (opzionale)
            "citta": "Milano", // (opzionale)
            "cap": "20100", // (opzionale)
            "provincia": "MI", // (opzionale)
            "telefono": "3331234567", // (opzionale)
            "email": "mario.rossi@example.com", // (opzionale, unico)
            "data_iscrizione": "2023-01-10", // YYYY-MM-DD (opzionale, default data corrente)
            "note": "Nessuna nota" // (opzionale)
        }
        ```
    *   **Risposta (201 Created):** Dettagli del socio creato.
        ```json
        // Esempio
        {
            "id": 1,
            "nome": "Mario",
            "cognome": "Rossi",
            // ... tutti gli altri campi ...
            "attivo": true
        }
        ```
    *   **Risposta (400 Bad Request):** Se i dati forniti non sono validi (es. campi obbligatori mancanti, date errate).
    *   **Risposta (409 Conflict):** Se email o codice fiscale appartengono già a un altro socio (vale anche per PUT).
    *   **Risposta (500 Internal Server Error):** In caso di altri errori interni.

*   **GET `/api/soci`**
    *   **Descrizione:** Recupera un elenco di soci. Di default, restituisce solo i soci attivi.
    *   **Parametri Query (opzionali):**
        *   `nome` (string): Filtra per nome (case-insensitive, match parziale).
        *   `cognome` (string): Filtra per cognome (case-insensitive, match parziale).
        *   `codice_fiscale` (string): Filtra per codice fiscale (case-insensitive, match parziale).
        *   `attivo` (boolean: `true` o `false`): Filtra per stato attivo o non attivo. Se non specificato, di default `attivo=true`.
    *   **Risposta (200 OK):** Array di oggetti socio.
        ```json
        [
            { "id": 1, "nome": "Mario", ... },
            { "id": 2, "nome": "Luigi", ... }
        ]
        ```

*   **GET `/api/soci/<int:id_socio>`**
    *   **Descrizione:** Recupera i dettagli di un singolo socio.
    *   **Risposta (200 OK):** Oggetto JSON con i dettagli del socio.
    *   **Risposta (404 Not Found):** Se il socio con l'ID specificato non esiste.

*   **PUT `/api/soci/<int:id_socio>`**
    *   **Descrizione:** Aggiorna i dettagli di un socio esistente.
    *   **Request Body (JSON):** Campi da aggiornare (vedi POST per i campi disponibili). Anche `attivo` (boolean) può essere aggiornato per riattivare un socio.
    *   **Risposta (200 OK):** Oggetto JSON con i dettagli del socio aggiornato.
    *   **Risposta (404 Not Found):** Se il socio non esiste.
    *   **Risposta (400 Bad Request):** Se i dati forniti non sono validi.

*   **DELETE `/api/soci/<int:id_socio>`**
    *   **Descrizione:** Archivia un socio (imposta `attivo = false`). Non è una cancellazione fisica.
    *   **Risposta (200 OK):**
        ```json
        {
            "messaggio": "Socio archiviato con successo"
        }
        ```
    *   **Risposta (404 Not Found):** Se il socio non esiste.

*   **GET `/api/soci/export/excel`**
    *   **Descrizione:** Esporta l'elenco dei soci attualmente attivi in un file Excel (`.xlsx`).
    *   **Risposta (200 OK):** File Excel (`elenco_soci_attivi.xlsx`).
    *   **Risposta (500 Internal Server Error):** Se si verifica un errore durante la generazione del file.

---

Questo README dovrebbe fornire una buona panoramica del progetto.
