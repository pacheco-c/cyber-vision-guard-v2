# --- server/app.py ---
import re
import sys
from datetime import datetime
from io import BytesIO
from pathlib import Path
from threading import Lock

SERVER_DIR = Path(__file__).resolve().parent
sys.path.append(str(SERVER_DIR.parent / "src"))

from flask import Flask, abort, jsonify, render_template, request, send_file

from database_manager import ErroreDatabase, leggi_eventi, salva_evento
from security.decryptor import DatiNonValidi, decifra_bytes, decifra_evento
from security.hash_chain import (
    CatenaIllegibile, crea_blocco, leggi_catena, riga_integra, salva_catena, verifica_catena,
)

LOGS_DIR = SERVER_DIR / "received_logs"
IMAGES_DIR = SERVER_DIR / "received_images"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # richieste fino a 20 MB
app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]
blocco_scrittura = Lock()  # un solo evento alla volta aggiorna la catena


@app.after_request
def intestazioni_sicurezza(risposta):
    risposta.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "frame-ancestors 'none'"
    )
    risposta.headers["X-Content-Type-Options"] = "nosniff"
    risposta.headers["Cache-Control"] = "no-store"
    return risposta


def errore(messaggio, codice):
    print(f"⚠️ Evento rifiutato: {messaggio}")
    return jsonify({"status": "error", "message": messaggio}), codice


@app.route("/api/alert", methods=["POST"])
def ricevi_alert():
    """
    Riceve un evento cifrato e la sua immagine.
    Nulla viene scritto su disco prima di averne verificato l'autenticità.
    """
    file_log = request.files.get("file")
    file_img = request.files.get("image")
    if file_log is None:
        return errore("Nessun evento ricevuto", 400)

    log_cifrato = file_log.read()
    img_cifrata = file_img.read() if file_img else None
    try:
        evento = decifra_evento(log_cifrato, img_cifrata)
    except DatiNonValidi as e:
        return errore(str(e), 403)

    # I nomi scelti dal client vengono ignorati: si usa l'id già verificato
    nome = f"{evento['id']}.enc"
    with blocco_scrittura:
        try:
            catena = leggi_catena()
        except CatenaIllegibile as e:
            return errore(str(e), 500)
        if any(b["evento"]["id"] == evento["id"] for b in catena):
            return errore("Evento già registrato", 409)

        blocco = crea_blocco(catena, evento)
        LOGS_DIR.mkdir(exist_ok=True)
        (LOGS_DIR / nome).write_bytes(log_cifrato)
        if img_cifrata is not None:
            IMAGES_DIR.mkdir(exist_ok=True)
            (IMAGES_DIR / nome).write_bytes(img_cifrata)
        try:
            salva_evento(evento, blocco["hash"], blocco["hash_precedente"],
                         nome if img_cifrata is not None else None)
        except ErroreDatabase as e:
            (LOGS_DIR / nome).unlink()
            (IMAGES_DIR / nome).unlink(missing_ok=True)
            print(f"❌ Errore database: {e}")  # i dettagli restano sul server
            return errore("Database non disponibile", 503)
        salva_catena(catena + [blocco])

    print(f"💾 Evento registrato: {evento['id']}")
    return jsonify({"status": "ok", "message": "Evento registrato"})


@app.route("/image/<nome>")
def mostra_immagine(nome):
    """Decifra un'immagine in memoria e la invia al browser."""
    percorso = IMAGES_DIR / nome
    if not re.fullmatch(r"[0-9a-f]{32}\.enc", nome) or not percorso.is_file():
        abort(404)
    try:
        return send_file(BytesIO(decifra_bytes(percorso.read_bytes())), mimetype="image/jpeg")
    except DatiNonValidi:
        abort(500)


def formatta(timestamp):
    return datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y %H:%M:%S")


@app.route("/dashboard")
def dashboard():
    try:
        catena = leggi_catena()
        catena_ok = verifica_catena(catena)
    except CatenaIllegibile:
        catena, catena_ok = [], False
    try:
        eventi, db_ok = leggi_eventi(), True
    except ErroreDatabase as e:
        print(f"❌ Errore database: {e}")
        eventi, db_ok = [], False

    blocchi = {b["hash"]: b for b in catena}
    for ev in eventi:
        ev["integro"] = catena_ok and riga_integra(ev, blocchi)
        ev["inizio"] = formatta(ev["timestamp_inizio"])
        ev["fine"] = formatta(ev["timestamp_fine"])

    dati_grafico = {
        "labels": [ev["id"] for ev in eventi],
        "durate": [ev["durata"] for ev in eventi],
        "tooltips": [f"{ev['inizio']} ({ev['tipo']})" for ev in eventi],
    }
    return render_template(
        "dashboard.html", eventi=eventi, catena_ok=catena_ok,
        blocchi=len(catena), db_ok=db_ok, dati_grafico=dati_grafico,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
