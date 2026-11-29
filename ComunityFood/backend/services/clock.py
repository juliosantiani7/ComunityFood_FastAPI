"""Fechas guardadas sin zona en la base, interpretadas siempre como UTC."""
from datetime import datetime,timezone

def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)
