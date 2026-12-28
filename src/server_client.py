# --- src/server_client.py ---
import requests

SERVER_URL = "http://127.0.0.1:5000/api/alert"


def invia_file_al_server(percorso_log, percorso_immagine=None):
    """
    Invia al server un evento cifrato e, se c'è, la sua immagine cifrata.
    Restituisce True solo se il server ha confermato il salvataggio.
    """
    files = {"file": ("evento.enc", percorso_log.read_bytes())}
    if percorso_immagine:
        files["image"] = ("immagine.enc", percorso_immagine.read_bytes())

    try:
        # Senza timeout, un server bloccato fermerebbe anche la webcam
        risposta = requests.post(SERVER_URL, files=files, timeout=5)
    except requests.RequestException as e:
        print(f"🚨 Server non raggiungibile: {e}")
        return False

    if risposta.status_code != 200:
        print(f"⚠️ Evento rifiutato ({risposta.status_code}): {risposta.text}")
        return False
    print("✅ Evento inviato con successo.")
    return True
