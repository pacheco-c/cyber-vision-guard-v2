import json
import stat

import pytest

from security import hash_chain
from security.chiavi import carica_chiave
from security.decryptor import DatiNonValidi, decifra_bytes, decifra_evento
from security.encryptor import cifra_evento


def test_chiavi_diverse_stabili_e_private(tmp_path):
    chiave = carica_chiave("secret.key")
    assert carica_chiave("secret.key") == chiave
    assert carica_chiave("chain.key") != chiave
    assert stat.S_IMODE((tmp_path / "keys" / "secret.key").stat().st_mode) == 0o600


def test_evento_e_immagine_cifrati_e_decifrati(evento):
    log, img = cifra_evento(evento, b"jpeg")
    assert b"persona" not in log.read_bytes()
    assert decifra_evento(log.read_bytes(), img.read_bytes()).items() >= evento.items()
    assert decifra_bytes(img.read_bytes()) == b"jpeg"


def test_un_byte_modificato_viene_scoperto(evento):
    dati = bytearray(cifra_evento(evento)[0].read_bytes())
    dati[40] = ord("A") if dati[40] != ord("A") else ord("B")
    with pytest.raises(DatiNonValidi):
        decifra_evento(bytes(dati))


def test_immagine_di_un_altro_evento_rifiutata(evento):
    log, _ = cifra_evento(evento, b"prima")
    _, altra = cifra_evento(evento, b"seconda")
    with pytest.raises(DatiNonValidi):
        decifra_evento(log.read_bytes(), altra.read_bytes())
    with pytest.raises(DatiNonValidi):
        decifra_evento(log.read_bytes())


def costruisci_catena(n=3):
    catena = []
    for i in range(n):
        catena.append(hash_chain.crea_blocco(catena, {"id": str(i), "durata": i}))
    return catena


def test_catena_integra():
    assert hash_chain.verifica_catena([])
    assert hash_chain.verifica_catena(costruisci_catena())


@pytest.mark.parametrize("indice", [0, 1, 2])  # 2 = ultimo blocco
def test_blocco_modificato_viene_scoperto(indice):
    catena = costruisci_catena()
    catena[indice]["evento"]["durata"] = 99
    assert not hash_chain.verifica_catena(catena)


def test_blocco_rimosso_dal_centro_viene_scoperto():
    catena = costruisci_catena()
    del catena[1]
    assert not hash_chain.verifica_catena(catena)


def test_senza_chiave_non_si_puo_ricostruire_la_catena(tmp_path, monkeypatch):
    """Un attaccante ricalcola tutti gli hash, ma non conosce chain.key."""
    monkeypatch.setenv("CVG_KEY_DIR", str(tmp_path / "chiavi_attaccante"))
    falsa = costruisci_catena()
    monkeypatch.setenv("CVG_KEY_DIR", str(tmp_path / "keys"))
    assert not hash_chain.verifica_catena(falsa)


def test_catena_danneggiata_non_viene_azzerata():
    hash_chain.CHAIN_FILE.write_text("{rotto")
    with pytest.raises(hash_chain.CatenaIllegibile):
        hash_chain.leggi_catena()
    assert hash_chain.CHAIN_FILE.read_text() == "{rotto"
    hash_chain.CHAIN_FILE.write_text(json.dumps([{"evento": {}}]))
    with pytest.raises(hash_chain.CatenaIllegibile):
        hash_chain.leggi_catena()
