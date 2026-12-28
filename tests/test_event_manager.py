import pytest

import event_manager


@pytest.fixture
def orologio(monkeypatch):
    ora = [100.0]
    monkeypatch.setattr(event_manager.time, "time", lambda: ora[0])
    monkeypatch.setattr(event_manager, "evento_attivo", False)
    return ora


def test_evento_valido(orologio):
    assert event_manager.gestisci_evento(True) is None
    orologio[0] += 3
    assert event_manager.gestisci_evento(True) is None
    evento = event_manager.gestisci_evento(False)
    assert evento["durata"] == 3 and evento["tipo"] == "persona_rilevata"


def test_evento_troppo_breve_ignorato(orologio):
    event_manager.gestisci_evento(True)
    orologio[0] += 1
    assert event_manager.gestisci_evento(False) is None
