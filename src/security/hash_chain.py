# --- src/security/hash_chain.py ---
"""
Catena di integrità degli eventi.

Ogni blocco contiene un HMAC-SHA256 calcolato su evento + hash del blocco
precedente. Con un semplice SHA256 chi modifica il file potrebbe ricalcolare
tutti gli hash; con l'HMAC serve anche la chiave chain.key.
"""
import hashlib
import hmac
import json
import os

from security.chiavi import PROJECT_ROOT, carica_chiave

CHAIN_FILE = PROJECT_ROOT / "server" / "hash_chain.json"
HASH_INIZIALE = "0" * 64


class CatenaIllegibile(Exception):
    """Il file della catena esiste ma non è leggibile."""


def leggi_catena():
    """Restituisce la lista dei blocchi (vuota se il file non esiste)."""
    if not CHAIN_FILE.exists():
        return []
    try:
        catena = json.loads(CHAIN_FILE.read_text())
        for blocco in catena:
            blocco["evento"]["id"], blocco["hash"], blocco["hash_precedente"]
        return catena
    except (ValueError, KeyError, TypeError) as e:
        # Mai ricominciare da zero: cancellerebbe le tracce di una manomissione.
        raise CatenaIllegibile("hash_chain.json danneggiato") from e


def calcola_hash(evento, hash_precedente):
    messaggio = json.dumps(evento, sort_keys=True).encode() + hash_precedente.encode()
    return hmac.new(carica_chiave("chain.key"), messaggio, hashlib.sha256).hexdigest()


def crea_blocco(catena, evento):
    """Prepara il blocco successivo, senza ancora salvarlo."""
    precedente = catena[-1]["hash"] if catena else HASH_INIZIALE
    return {
        "evento": evento,
        "hash_precedente": precedente,
        "hash": calcola_hash(evento, precedente),
    }


def salva_catena(catena):
    """Scrive su un file temporaneo e lo sostituisce, così non resta mai a metà."""
    temporaneo = CHAIN_FILE.with_name(CHAIN_FILE.name + ".tmp")
    temporaneo.write_text(json.dumps(catena, indent=4))
    os.replace(temporaneo, CHAIN_FILE)


def verifica_catena(catena):
    """True se tutti i blocchi, ultimo compreso, sono integri e collegati."""
    precedente = HASH_INIZIALE
    for i, blocco in enumerate(catena):
        atteso = calcola_hash(blocco["evento"], precedente)
        if blocco["hash_precedente"] != precedente or not hmac.compare_digest(
            atteso, str(blocco["hash"])
        ):
            print(f"❌ Errore di integrità al blocco {i}")
            return False
        precedente = blocco["hash"]
    return True


def riga_integra(riga, blocchi_per_hash):
    """True se una riga del database coincide con il suo blocco nella catena."""
    blocco = blocchi_per_hash.get(riga["hash_corrente"])
    if blocco is None or riga["hash_precedente"] != blocco["hash_precedente"]:
        return False
    evento = blocco["evento"]
    immagine = f"{evento['id']}.enc" if evento["immagine_sha256"] else None
    return (
        riga["tipo"] == evento["tipo"]
        and riga["screenshot_path"] == immagine
        and all(
            abs(riga[c] - evento[c]) < 0.001
            for c in ("timestamp_inizio", "timestamp_fine", "durata")
        )
    )
