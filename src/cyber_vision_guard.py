# --- src/cyber_vision_guard.py ---
import os

import cv2
from dotenv import load_dotenv
from ultralytics import YOLO

from event_manager import gestisci_evento
from security.chiavi import PROJECT_ROOT
from security.encryptor import cifra_evento
from server_client import invia_file_al_server

ROSSO, GIALLO, VERDE, BIANCO = (0, 0, 255), (0, 255, 255), (0, 255, 0), (255, 255, 255)
AREA_MINIMA = 800
CONFIDENZA_MINIMA = 0.5


def rileva_movimento(grigio_precedente, grigio_corrente):
    """Confronta due frame e restituisce i rettangoli delle zone cambiate."""
    differenza = cv2.absdiff(grigio_precedente, grigio_corrente)
    _, soglia = cv2.threshold(differenza, 30, 255, cv2.THRESH_BINARY)
    soglia = cv2.GaussianBlur(soglia, (5, 5), 0)
    contorni, _ = cv2.findContours(soglia, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    return [cv2.boundingRect(c) for c in contorni if cv2.contourArea(c) > AREA_MINIMA]


def rileva_persone(model, frame):
    """Restituisce [(x1, y1, x2, y2, confidenza)] per ogni persona trovata."""
    risultato = model(frame, verbose=False)[0]
    return [
        (*map(int, box.xyxy[0]), float(box.conf[0]))
        for box in risultato.boxes
        if risultato.names[int(box.cls[0])] == "person"
        and float(box.conf[0]) > CONFIDENZA_MINIMA
    ]


def registra_evento(evento, frame):
    """Cifra evento e screenshot, poi li invia al server."""
    ok, jpeg = cv2.imencode(".jpg", frame)
    log, immagine = cifra_evento(evento, jpeg.tobytes() if ok else None)
    invia_file_al_server(log, immagine)


def main():
    load_dotenv(PROJECT_ROOT / ".env")
    print("Avvio Cyber-Vision Guard...")
    # Se yolov8n.pt non c'è, Ultralytics lo scarica al primo avvio
    model = YOLO(str(PROJECT_ROOT / "yolov8n.pt"))

    cap = cv2.VideoCapture(os.environ.get("CVG_SOURCE") or 0)
    ret, frame = cap.read()
    if not ret:
        raise SystemExit("Errore: impossibile leggere dalla webcam.")
    grigio_precedente = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    frame_persona = None  # ultimo frame in cui la persona era visibile
    print("Sistema inizializzato correttamente. Premi 'q' per uscire.")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        grigio = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # YOLO è pesante: parte solo se qualcosa si è mosso
        movimenti = rileva_movimento(grigio_precedente, grigio)
        persone = rileva_persone(model, frame) if movimenti else []

        for x, y, w, h in movimenti:
            cv2.rectangle(frame, (x, y), (x + w, y + h), VERDE, 2)
        for x1, y1, x2, y2, conf in persone:
            cv2.rectangle(frame, (x1, y1), (x2, y2), ROSSO, 2)
            cv2.putText(frame, f"Persona {conf:.2f}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, ROSSO, 2)
        if persone:
            frame_persona = frame.copy()

        # L'evento si chiude quando la persona non è più visibile: lo
        # screenshot da salvare è quindi l'ultimo in cui c'era.
        evento = gestisci_evento(bool(persone))
        if evento:
            registra_evento(evento, frame_persona)

        if persone:
            stato, colore = "PERSONA IN MOVIMENTO RILEVATA", ROSSO
        elif movimenti:
            stato, colore = "Movimento rilevato (in analisi...)", GIALLO
        else:
            stato, colore = "Nessun movimento", BIANCO
        cv2.putText(frame, stato, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, colore, 2)

        grigio_precedente = grigio
        cv2.imshow("Cyber-Vision Guard - Motion + AI", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Sistema arrestato correttamente.")


if __name__ == "__main__":
    main()
