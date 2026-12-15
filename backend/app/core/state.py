import time
from app.core.config import SESSION_TTL_SECONDS

sessions_db: dict[str, dict] = {}


def bereinige_abgelaufene_sessions() -> None:
    """Entfernt inaktive Sitzungen nach Ablauf der festgelegten Speicherdauer aus dem Arbeitsspeicher."""
    jetzt = time.time()
    abgelaufen = [
        sid
        for sid, daten in sessions_db.items()
        if jetzt - daten.get("_last_access", 0) > SESSION_TTL_SECONDS
    ]
    for sid in abgelaufen:
        sessions_db.pop(sid, None)


def speichere_session(session_id: str, data: dict) -> None:
    bereinige_abgelaufene_sessions()
    data["_last_access"] = time.time()
    sessions_db[session_id] = data


def hole_session(session_id: str) -> dict | None:
    """Lädt eine aktive Sitzung anhand ihrer Kennung und aktualisiert den letzten Zugriffszeitpunkt."""
    bereinige_abgelaufene_sessions()
    session = sessions_db.get(session_id)
    if session is not None:
        session["_last_access"] = time.time()
    return session


def loesche_session(session_id: str) -> bool:
    return sessions_db.pop(session_id, None) is not None
