# --- src/security/encryptor.py ---
"""
Cifratura lato client.

Fernet unisce AES-128-CBC e HMAC-SHA256: chi non ha la chiave non può né
leggere un file né crearne uno che il server accetti.
"""
import hashlib
import json
import uuid

from cryptography.fernet import Fernet

from security.chiavi import PROJECT_ROOT, carica_chiave

LOGS_DIR = PROJECT_ROOT / "logs"
FRAMES_DIR = PROJECT_ROOT / "frames_encrypted"


def cifra_evento(evento, immagine_jpeg=None):
    """
    Cifra un evento e la sua immagine (bytes JPEG) e li salva su disco.
    L'immagine in chiaro non viene mai scritta su disco.

    All'evento vengono aggiunti:
    - id: identificativo casuale, permette al server di rifiutare i duplicati
    - immagine_sha256: impronta dell'immagine, la lega a questo evento

    Restituisce (percorso_log, percorso_immagine o None).
    """
    fernet = Fernet(carica_chiave("secret.key"))
    id_evento = uuid.uuid4().hex
    evento = {**evento, "id": id_evento, "immagine_sha256": None}

    percorso_img = None
    if immagine_jpeg is not None:
        evento["immagine_sha256"] = hashlib.sha256(immagine_jpeg).hexdigest()
        FRAMES_DIR.mkdir(exist_ok=True)
        percorso_img = FRAMES_DIR / f"{id_evento}.enc"
        percorso_img.write_bytes(fernet.encrypt(immagine_jpeg))

    LOGS_DIR.mkdir(exist_ok=True)
    percorso_log = LOGS_DIR / f"{id_evento}.enc"
    percorso_log.write_bytes(fernet.encrypt(json.dumps(evento).encode()))
    print(f"🔐 Evento cifrato e salvato: {percorso_log.name}")
    return percorso_log, percorso_img
