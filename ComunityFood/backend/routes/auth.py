from backend.services.clock import utc_now
from datetime import datetime
import hashlib
from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from backend.models.entities import User, Invitation, Membership, Restaurant
from backend.services.security import current_user, form_data, field, email_address, hash_password, verify_password, notice
from backend.services.pages import render, redirect

router=APIRouter()

@router.get("/")
@router.get("/login")
def login_page(request: Request):
    if request.session.get("uid"):
        return redirect("/home")
    with request.app.state.Session() as db:
        return render(request,"login.html",db)

@router.post("/login")
async def login(request: Request):
    form=await form_data(request)
    email=field(form,"email",maximum=160).lower()
    request.app.state.throttle.check(("login",request.client.host,email))
    with request.app.state.Session() as db:
        user=db.scalar(select(User).where(User.email==email))
        if not user or user.role != form.get("role") or not verify_password(str(form.get("password","")),user.password_hash):
            notice(request,"El correo, la contraseña o el perfil no coinciden.")
            return redirect("/login")
        request.session.clear();request.session["uid"]=user.id
    return redirect("/home")

@router.post("/logout")
async def logout(request: Request):
    await form_data(request)
    request.session.clear()
    return redirect("/login")

@router.get("/register")
def register_page(request: Request):
    with request.app.state.Session() as db:
        return render(request,"register.html",db)

@router.post("/register")
async def register(request: Request):
    form=await form_data(request)
    request.app.state.throttle.check(("register",request.client.host))
    name=field(form,"name",maximum=80);email=email_address(field(form,"email",maximum=160))
    role=str(form.get("role"))
    if role not in ("cliente","dueno"):
        raise HTTPException(400,"Los trabajadores ingresan mediante una invitación.")
    password=hash_password(str(form.get("password","")))
    with request.app.state.Session() as db:
        if db.scalar(select(User.id).where(User.email==email)):
            notice(request,"Ese correo ya está registrado. Inicia sesión.")
            return redirect("/register")
        db.add(User(name=name,email=email,password_hash=password,role=role))
        try:db.commit()
        except IntegrityError:
            db.rollback();notice(request,"Ese correo ya fue registrado.");return redirect("/register")
    notice(request,"Cuenta creada. Ya puedes iniciar sesión.")
    return redirect("/login")

@router.get("/profile")
def profile(request: Request):
    with request.app.state.Session() as db:
        user=current_user(request,db)
        return render(request,"profile.html",db,user,nav="profile")

@router.post("/profile")
async def profile_update(request: Request):
    form=await form_data(request)
    with request.app.state.Session() as db:
        user=current_user(request,db)
        user.name=field(form,"name",maximum=80)
        db.commit()
    notice(request,"Actualizaste tu nombre.")
    return redirect("/profile")

@router.get("/invitation")
def invitation_page(request: Request, token: str=""):
    with request.app.state.Session() as db:
        inv=db.scalar(select(Invitation).where(Invitation.token_hash==hashlib.sha256(token.encode()).hexdigest()))
        if not inv or inv.used or inv.expires<utc_now():
            raise HTTPException(400,"La invitación no es válida o ya venció.")
        local=db.get(Restaurant,inv.restaurant_id)
        return render(request,"invitation.html",db,token=token,email=inv.email,restaurant_name=local.name)

@router.post("/invitation")
async def invitation_accept(request: Request):
    form=await form_data(request)
    request.app.state.throttle.check(("invite",request.client.host))
    token=field(form,"token",maximum=100)
    with request.app.state.Session() as db:
        inv=db.scalar(select(Invitation).where(Invitation.token_hash==hashlib.sha256(token.encode()).hexdigest()))
        if not inv or inv.used or inv.expires<utc_now():
            raise HTTPException(400,"La invitación no es válida o ya venció.")
        user=db.scalar(select(User).where(User.email==inv.email))
        if user and (user.role!="trabajador" or not verify_password(str(form.get("password","")),user.password_hash)):
            raise HTTPException(400,"El correo ya existe. Usa la contraseña de su cuenta de trabajador.")
        if not user:
            user=User(name=field(form,"name",maximum=80),email=inv.email,role="trabajador",password_hash=hash_password(str(form.get("password",""))))
            db.add(user);db.flush()
        # Consumo atómico de un solo uso: no aceptamos códigos arbitrarios.
        result=db.execute(update(Invitation).where(Invitation.id==inv.id,Invitation.used==False,Invitation.expires>=utc_now()).values(used=True))
        if result.rowcount!=1:
            db.rollback();raise HTTPException(409,"La invitación ya se utilizó.")
        membership=db.scalar(select(Membership).where(Membership.restaurant_id==inv.restaurant_id,Membership.user_id==user.id))
        if membership:membership.active=True
        else:db.add(Membership(restaurant_id=inv.restaurant_id,user_id=user.id,active=True))
        try:db.commit()
        except IntegrityError:
            db.rollback();raise HTTPException(409,"Se actualizó el acceso en otra sesión. Inicia sesión.")
    notice(request,"Invitación aceptada. Ingresa como trabajador.")
    return redirect("/login")
