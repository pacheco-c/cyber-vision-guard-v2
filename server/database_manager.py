# --- server/database_manager.py ---
import os
from contextlib import closing
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

ErroreDatabase = mysql.connector.Error


def crea_connessione():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        database=os.environ.get("DB_NAME", "cyber_vision_guard_v2"),
    )


def salva_evento(evento, hash_corrente, hash_precedente, screenshot):
    """Salva un evento. Se qualcosa va storto solleva ErroreDatabase."""
    with closing(crea_connessione()) as conn, closing(conn.cursor()) as cursor:
        cursor.execute(
            """
            INSERT INTO eventi (timestamp_inizio, timestamp_fine, durata, tipo,
                                hash_corrente, hash_precedente, screenshot_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (evento["timestamp_inizio"], evento["timestamp_fine"], evento["durata"],
             evento["tipo"], hash_corrente, hash_precedente, screenshot),
        )
        conn.commit()


def leggi_eventi():
    """Restituisce gli ultimi 100 eventi come lista di dizionari."""
    with closing(crea_connessione()) as conn, closing(conn.cursor(dictionary=True)) as cursor:
        cursor.execute("SELECT * FROM eventi ORDER BY timestamp_inizio DESC LIMIT 100")
        return cursor.fetchall()
