# --- src/security/decryptor.py ---
"""Decifratura e verifica lato server."""
import hashlib
import hmac
import json
import math
import re

from cryptography.fernet import Fernet, InvalidToken

from security.chiavi import carica_chiave


class DatiNonValidi(Exception):
    """I dati non sono autentici, sono stati alterati o sono incompleti."""


def decifra_bytes(dati_cifrati):
    """
    Decifra i dati in memoria. Fernet controlla prima l'HMAC: se manca la
    chiave giusta o è cambiato anche un solo byte, la decifratura fallisce.
    """
    try:
        return Fernet(carica_chiave("secret.key")).decrypt(dati_cifrati)
    except InvalidToken:
        raise DatiNonValidi("dati non autentici o alterati") from None


def decifra_evento(dati_cifrati, immagine_cifrata=None):
    """
    Decifra un evento, ne controlla i campi e verifica che l'immagine
    ricevuta sia proprio quella a cui l'evento si riferisce.
    """
    try:
        evento = json.loads(decifra_bytes(dati_cifrati))
        valido = (
            re.fullmatch(r"[0-9a-f]{32}", evento["id"])
            and isinstance(evento["tipo"], str)
            and len(evento["tipo"]) <= 50
            and all(
                type(evento[c]) in (int, float) and math.isfinite(evento[c])
                for c in ("timestamp_inizio", "timestamp_fine", "durata")
            )
        )
        impronta_attesa = evento["immagine_sha256"]
    except (ValueError, KeyError, TypeError):
        valido = False
    if not valido:
        raise DatiNonValidi("evento incompleto o malformato")

    if (impronta_attesa is None) != (immagine_cifrata is None):
        raise DatiNonValidi("immagine mancante o inattesa")
    if immagine_cifrata is not None:
        impronta = hashlib.sha256(decifra_bytes(immagine_cifrata)).hexdigest()
        if not hmac.compare_digest(impronta, str(impronta_attesa)):
            raise DatiNonValidi("l'immagine non corrisponde all'evento")
    return evento
