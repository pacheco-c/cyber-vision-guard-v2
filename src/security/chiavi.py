# --- src/security/chiavi.py ---
"""
Gestione delle chiavi segrete.

Le chiavi stanno nella cartella keys/ (esclusa da Git) e vengono create al
primo utilizzo. Sono due, perché ogni chiave deve avere un solo scopo:
- secret.key: cifra eventi e immagini (Fernet), condivisa da client e server
- chain.key:  autentica la catena di hash (HMAC), usata solo dal server
"""
import os
from pathlib import Path

from cryptography.fernet import Fernet

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def carica_chiave(nome):
    """Restituisce la chiave richiesta, creandola se non esiste ancora."""
    cartella = Path(os.environ.get("CVG_KEY_DIR") or PROJECT_ROOT / "keys")
    cartella.mkdir(parents=True, exist_ok=True, mode=0o700)
    percorso = cartella / nome
    try:
        # O_EXCL: se il file esiste già non viene mai sovrascritto.
        # 0o600: solo il proprietario può leggerlo.
        fd = os.open(percorso, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return percorso.read_bytes()
    chiave = Fernet.generate_key()  # 32 byte casuali in base64
    with os.fdopen(fd, "wb") as f:
        f.write(chiave)
    return chiave
