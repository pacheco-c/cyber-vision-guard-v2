# Cyber-Vision Guard

Sistema di sorveglianza locale che rileva le persone tramite webcam, cifra
ogni evento con il suo screenshot, lo invia a un server Flask che ne verifica
l'autenticità, lo salva su MySQL e lo mostra in una dashboard web.

Progetto personale che unisce visione artificiale (OpenCV, YOLOv8),
cybersecurity (cifratura autenticata, HMAC, hash chain) e sviluppo web
(Flask, Chart.js).

![Dashboard con dati di prova](documents/dashboard.png)

*Dashboard con dati di prova.*

## Come funziona

```
Webcam
  │  rilevamento del movimento (OpenCV, differenza tra frame)
  ▼
Verifica persona (YOLOv8)
  │  scarto degli eventi più brevi di 2 secondi
  ▼
Cifratura autenticata di evento e screenshot (Fernet)
  │  invio HTTP
  ▼
Server Flask
  │  verifica autenticità, controllo duplicati, hash chain (HMAC-SHA256)
  ▼
MySQL ──► Dashboard web (verifica di integrità + grafico)
```

## Struttura

```
src/
  cyber_vision_guard.py   # client: movimento + YOLO + invio degli eventi
  event_manager.py        # inizio/fine evento e durata minima
  server_client.py        # invio HTTP al server
  security/
    chiavi.py             # creazione e lettura delle chiavi
    encryptor.py          # cifratura (client)
    decryptor.py          # decifratura e verifica (server)
    hash_chain.py         # catena di integrità
server/
  app.py                  # riceve gli eventi ed espone la dashboard
  database_manager.py     # query MySQL
  schema.sql              # creazione di database e tabella
  templates/, static/     # dashboard
tests/                    # test automatici
archive/                  # primo prototipo (solo movimento, senza YOLO)
documents/                # idea iniziale e diario di sviluppo
```

## Installazione

Servono Python 3.9+, un server MySQL locale e una webcam.

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

mysql -u root -p < server/schema.sql
cp .env.example .env      # poi inserisci le credenziali MySQL
```

Le chiavi (`keys/`) vengono create al primo utilizzo e il modello
`yolov8n.pt` viene scaricato da Ultralytics al primo avvio.

## Avvio

In due terminali, dalla cartella del progetto:

```bash
python server/app.py                # dashboard: http://127.0.0.1:5000/dashboard
python src/cyber_vision_guard.py    # webcam; premi q nella finestra per uscire
```

Per usare un video al posto della webcam:

```bash
CVG_SOURCE=video.mp4 python src/cyber_vision_guard.py
```

## Test

```bash
pip install -r requirements-dev.txt
pytest
```

Non richiedono webcam, YOLO o MySQL (il database è simulato). Coprono, tra
l'altro, dati alterati, chiavi sbagliate, eventi ripetuti, nomi di file
malevoli e manomissioni della catena e del database.

## Sicurezza

| Minaccia | Contromisura |
|---|---|
| Lettura di eventi e immagini salvati | Cifratura Fernet (AES-128-CBC); lo screenshot non viene mai scritto in chiaro su disco |
| Eventi falsi o modificati inviati al server | Fernet include un HMAC-SHA256: senza la chiave il server rifiuta i dati, prima di salvarli |
| Immagine sostituita con quella di un altro evento | L'evento cifrato contiene l'impronta SHA256 della sua immagine |
| Evento valido inviato di nuovo | Ogni evento ha un id casuale; i duplicati vengono rifiutati |
| Nomi di file malevoli (path traversal) | I nomi ricevuti sono ignorati: il server usa l'id verificato |
| Modifica degli eventi già registrati | Hash chain con HMAC e chiave separata; ogni riga di MySQL è confrontata con la catena |

**Perché HMAC e non un semplice SHA256?** Uno SHA256 può ricalcolarlo
chiunque: chi modifica un evento può aggiornare anche l'hash. Un HMAC richiede
una chiave segreta. Non è però una *firma digitale*: client e server
condividono la stessa chiave, quindi non dimostra quale dei due ha creato il
dato. Per quello servirebbe una coppia di chiavi, ad esempio Ed25519.

### Limiti noti

- Chi ha accesso all'account del computer può leggere le chiavi.
- La rimozione degli ultimi blocchi della catena, o di righe intere da MySQL,
  non viene segnalata.
- La dashboard non ha login: il server ascolta solo su `127.0.0.1` e non va
  esposto in rete così com'è.
- Se il server è spento l'evento resta cifrato in `logs/`, ma non viene
  reinviato automaticamente.

Se usi il sistema dove passano altre persone, informale e rispetta le norme
sulla privacy.

## Licenza

[AGPL-3.0](LICENSE), la stessa di Ultralytics YOLOv8, da cui il progetto
dipende. Bootstrap e Chart.js, in `server/static/vendor/`, sono distribuiti con
licenza MIT.
