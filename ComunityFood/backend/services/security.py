"""Autenticación y autorización ejecutadas en el servidor."""
import hashlib
import secrets
import re
from collections import defaultdict
from time import monotonic
from fastapi import HTTPException
from sqlalchemy import select
from backend.models.entities import User, Restaurant, Membership

def hash_password(password):
    if not 8 <= len(password) <= 128:
        raise ValueError("La contraseña debe tener entre 8 y 128 caracteres.")
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return "scrypt$" + salt + "$" + digest

def verify_password(password, saved):
    if len(password) > 128:
        return False
    try:
        _, salt, digest = saved.split("$")
        actual = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
        return secrets.compare_digest(actual, digest)
    except (ValueError, TypeError):
        return False

def email_address(value):
    value = value.strip().lower()
    if len(value)>160 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise ValueError("Escribe un correo electrónico válido.")
    return value

def field(form, name, minimum=1, maximum=1000):
    val = str(form.get(name, "")).strip()
    if not minimum <= len(val) <= maximum:
        raise ValueError(f"Revisa el campo {name}: entre {minimum} y {maximum} caracteres.")
    return val

async def form_data(request):
    data = await request.form()
    token = str(data.get("csrf", ""))
    saved = request.session.get("csrf", "")
    if not token.isascii() or not saved or not secrets.compare_digest(token, saved):
        raise HTTPException(400, "El formulario venció. Vuelve a abrir la página.")
    return data

def current_user(request, db, roles=None):
    uid = request.session.get("uid")
    user = db.get(User, uid) if isinstance(uid, int) else None
    if not user:
        raise HTTPException(401, "Inicia sesión para continuar.")
    if roles and user.role not in roles:
        raise HTTPException(403, "Esta acción no está disponible para tu perfil.")
    return user

def authorize(db, user, restaurant_id, owner_only=False):
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(404, "No encontramos el restaurante.")
    owner = user.role == "dueno" and restaurant.owner_id == user.id
    worker = not owner_only and user.role == "trabajador" and db.scalar(
        select(Membership.id).where(Membership.restaurant_id==restaurant_id,
                                    Membership.user_id==user.id, Membership.active==True))
    if not owner and not worker:
        raise HTTPException(403, "No tienes acceso a este restaurante.")
    return restaurant

def allowed_restaurants(db, user):
    if user.role == "dueno":
        q=select(Restaurant).where(Restaurant.owner_id==user.id)
    elif user.role == "trabajador":
        q=select(Restaurant).join(Membership).where(Membership.user_id==user.id, Membership.active==True)
    else:
        return []
    return list(db.scalars(q.order_by(Restaurant.id)))

def notice(request, message):
    request.session["notice"] = message

class Throttle:
    """Límite local por cuenta y cliente. Para varios servidores usar un almacén compartido."""
    def __init__(self):
        self.attempts = defaultdict(list)

    def check(self, key, limit=10, window=60):
        now=monotonic()
        times=[t for t in self.attempts[key] if now-t<window]
        if len(times)>=limit:
            raise HTTPException(429, "Demasiados intentos. Espera un minuto.")
        times.append(now)
        self.attempts[key]=times
        if len(self.attempts)>5000:
            self.attempts.clear()
