import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "server")]

import app as server
from security import encryptor, hash_chain


@pytest.fixture(autouse=True)
def ambiente(tmp_path, monkeypatch):
    """Ogni test usa chiavi, file e database finti in una cartella temporanea."""
    monkeypatch.setenv("CVG_KEY_DIR", str(tmp_path / "keys"))
    monkeypatch.setattr(encryptor, "LOGS_DIR", tmp_path / "logs")
    monkeypatch.setattr(encryptor, "FRAMES_DIR", tmp_path / "frames_encrypted")
    monkeypatch.setattr(hash_chain, "CHAIN_FILE", tmp_path / "hash_chain.json")
    monkeypatch.setattr(server, "LOGS_DIR", tmp_path / "received_logs")
    monkeypatch.setattr(server, "IMAGES_DIR", tmp_path / "received_images")


@pytest.fixture
def righe(monkeypatch):
    """Tabella 'eventi' simulata in memoria."""
    tabella = []

    def salva(evento, corrente, precedente, screenshot):
        campi = ("timestamp_inizio", "timestamp_fine", "durata", "tipo")
        tabella.append({
            "id": len(tabella) + 1, **{c: evento[c] for c in campi},
            "hash_corrente": corrente, "hash_precedente": precedente,
            "screenshot_path": screenshot,
        })

    monkeypatch.setattr(server, "salva_evento", salva)
    monkeypatch.setattr(server, "leggi_eventi", lambda: [dict(r) for r in tabella])
    return tabella


@pytest.fixture
def client(righe):
    return server.app.test_client()


@pytest.fixture
def evento():
    return {"timestamp_inizio": 1000.0, "timestamp_fine": 1003.5,
            "durata": 3.5, "tipo": "persona_rilevata"}
