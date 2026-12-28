from io import BytesIO

import app as server
from database_manager import ErroreDatabase
from security import hash_chain
from security.encryptor import cifra_evento


def invia(client, log, img=None, nome="evento.enc"):
    dati = {"file": (BytesIO(log), nome)}
    if img is not None:
        dati["image"] = (BytesIO(img), nome)
    return client.post("/api/alert", data=dati)


def leggi(evento, immagine=None):
    log, img = cifra_evento(evento, immagine)
    return log.read_bytes(), img.read_bytes() if img else None


def file_ricevuti():
    return [f for d in (server.LOGS_DIR, server.IMAGES_DIR) if d.exists() for f in d.iterdir()]


def test_flusso_completo(client, righe, evento):
    for _ in range(2):
        assert invia(client, *leggi(evento, b"jpeg")).status_code == 200
    assert righe[1]["hash_precedente"] == righe[0]["hash_corrente"]
    immagine = client.get(f"/image/{righe[0]['screenshot_path']}")
    assert immagine.data == b"jpeg" and immagine.mimetype == "image/jpeg"
    pagina = client.get("/dashboard").text
    assert "2 blocchi coerenti" in pagina and "alterato" not in pagina


def test_dati_non_autentici_rifiutati_senza_salvare(client, righe):
    assert invia(client, b"non cifrato").status_code == 403
    assert client.post("/api/alert").status_code == 400
    assert not righe and not file_ricevuti()


def test_evento_cifrato_con_altra_chiave_rifiutato(client, righe, evento, tmp_path, monkeypatch):
    monkeypatch.setenv("CVG_KEY_DIR", str(tmp_path / "altre"))
    log, _ = leggi(evento)
    monkeypatch.setenv("CVG_KEY_DIR", str(tmp_path / "keys"))
    assert invia(client, log).status_code == 403
    assert not righe


def test_evento_incompleto_rifiutato(client, evento):
    del evento["durata"]
    assert invia(client, *leggi(evento)).status_code == 403


def test_stesso_evento_inviato_due_volte(client, righe, evento):
    log, _ = leggi(evento)
    assert invia(client, log).status_code == 200
    assert invia(client, log).status_code == 409
    assert len(righe) == 1


def test_nome_file_malevolo_ignorato(client, evento, tmp_path):
    assert invia(client, *leggi(evento, b"x"), nome="../../fuori.enc").status_code == 200
    assert not list(tmp_path.rglob("*fuori*"))
    assert len(file_ricevuti()) == 2


def test_immagini_solo_con_nome_valido(client):
    for nome in ("../app.py", "..%2fapp.py", "app.py", "a" * 32 + ".enc"):
        assert client.get(f"/image/{nome}").status_code == 404


def test_database_non_disponibile(client, evento, monkeypatch):
    def fallisce(*_):
        raise ErroreDatabase("password sbagliata per root")

    monkeypatch.setattr(server, "salva_evento", fallisce)
    monkeypatch.setattr(server, "leggi_eventi", fallisce)
    risposta = invia(client, *leggi(evento, b"x"))
    assert risposta.status_code == 503 and "root" not in risposta.text
    assert hash_chain.leggi_catena() == [] and not file_ricevuti()
    assert "Database non raggiungibile" in client.get("/dashboard").text


def test_riga_del_database_modificata_segnalata(client, righe, evento):
    invia(client, *leggi(evento))
    righe[0]["durata"] = 999
    assert "alterato" in client.get("/dashboard").text


def test_host_sconosciuto_rifiutato(client):
    assert client.get("/dashboard", headers={"Host": "sito-malevolo.example"}).status_code == 400
