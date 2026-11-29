from backend.services.clock import utc_now
from datetime import datetime,timedelta
import hashlib,secrets
from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import select,update
from backend.models.entities import User, Restaurant, Review, Membership, Invitation
from backend.services.security import current_user,form_data,field,authorize,allowed_restaurants,email_address,notice
from backend.services.pages import render,redirect
from backend.services.reviews import read_reviews,indicators,restaurant_stats

router=APIRouter()

def selection(db,user,rid=None):
    locals=allowed_restaurants(db,user)
    if rid is not None:return authorize(db,user,rid)
    return locals[0] if locals else None

@router.get("/dashboard")
def dashboard(request: Request,rid: int|None=None):
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno","trabajador"]);local=selection(db,user,rid)
        rows=read_reviews(db,local.id) if local else []
        return render(request,"dashboard.html",db,user,selected=local,stats=indicators(rows),rows=rows[:4])

@router.get("/manage/restaurants")
def manage_restaurants(request: Request):
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno"])
        restaurants=restaurant_stats(db,allowed_restaurants(db,user))
        return render(request,"manage_restaurants.html",db,user,restaurants=restaurants,nav="restaurants")

@router.post("/manage/restaurants")
async def create_restaurant(request: Request):
    form=await form_data(request)
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno"])
        db.add(Restaurant(owner_id=user.id,name=field(form,"name",maximum=100),
               cuisine=field(form,"cuisine",maximum=60),district=field(form,"district",maximum=60),
               address=field(form,"address",maximum=180),description=field(form,"description",maximum=1000)))
        db.commit()
    notice(request,"Registraste tu restaurante.")
    return redirect("/manage/restaurants")

@router.post("/manage/restaurants/{rid}")
async def edit_restaurant(request: Request,rid: int):
    form=await form_data(request)
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno"]);local=authorize(db,user,rid,True)
        for attr,length in [("name",100),("cuisine",60),("district",60),("address",180),("description",1000)]:
            setattr(local,attr,field(form,attr,maximum=length))
        local.active=form.get("active")=="on"
        db.commit()
    notice(request,"Información actualizada.")
    return redirect("/manage/restaurants")

@router.get("/manage/{rid}/reviews")
def inbox(request: Request,rid: int,state: str="",sentiment: str="",stars: str="",since: str=""):
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno","trabajador"]);local=authorize(db,user,rid)
        rows=read_reviews(db,rid)
        if state:rows=[r for r in rows if r["state"]==state]
        if sentiment:rows=[r for r in rows if (r["sentiment"] or "none")==sentiment]
        if stars:rows=[r for r in rows if str(r["stars"])==stars]
        if since:
            try:datetime.strptime(since,"%Y-%m-%d")
            except ValueError:raise HTTPException(400,"Fecha no válida.")
            rows=[r for r in rows if r["date"]>=since]
        return render(request,"reviews.html",db,user,selected=local,rows=rows,nav="reviews",filters=dict(state=state,sentiment=sentiment,stars=stars,since=since))

@router.post("/manage/{rid}/reviews/{review_id}/reply")
async def reply(request: Request,rid: int,review_id: int):
    form=await form_data(request)
    response=field(form,"response",maximum=1000)
    try:version=int(str(form.get("version")))
    except (ValueError,TypeError):raise HTTPException(400,"Versión no válida.")
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno","trabajador"]);authorize(db,user,rid)
        result=db.execute(update(Review).where(Review.id==review_id,Review.restaurant_id==rid,Review.response==None,Review.version==version).values(
            response=response,response_at=utc_now(),responder_id=user.id,version=Review.version+1))
        if not result.rowcount:raise HTTPException(409,"La reseña cambió o ya tiene respuesta. Revísala nuevamente.")
        db.commit()
    notice(request,"Publicaste la respuesta. El estado ahora es Respondida.")
    return redirect(f"/manage/{rid}/reviews")

@router.get("/manage/{rid}/team")
def team(request: Request,rid: int):
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno"]);local=authorize(db,user,rid,True)
        members=[dict(id=m.id,name=u.name,email=u.email,active=m.active) for m,u in db.execute(
            select(Membership,User).join(User,User.id==Membership.user_id).where(Membership.restaurant_id==rid))]
        return render(request,"team.html",db,user,selected=local,members=members,nav="team",
                      invitation=request.session.pop("new_invitation",None))

@router.post("/manage/{rid}/team/invite")
async def invite(request: Request,rid: int):
    form=await form_data(request);email=email_address(field(form,"email",maximum=160))
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno"]);authorize(db,user,rid,True)
        existing=db.scalar(select(User).where(User.email==email))
        if existing and existing.role!="trabajador":raise HTTPException(400,"Ese correo pertenece a una cuenta de cliente o dueño. Usa un correo de trabajador.")
        if existing and db.scalar(select(Membership.id).where(Membership.user_id==existing.id,Membership.restaurant_id==rid,Membership.active==True)):
            raise HTTPException(400,"Ese trabajador ya tiene acceso.")
        db.execute(update(Invitation).where(Invitation.restaurant_id==rid,Invitation.email==email).values(used=True))
        token=secrets.token_urlsafe(32)
        db.add(Invitation(restaurant_id=rid,email=email,token_hash=hashlib.sha256(token.encode()).hexdigest(),expires=utc_now()+timedelta(hours=48)))
        db.commit()
        request.session["new_invitation"]="/invitation?token="+token
    notice(request,"Invitación creada. En esta versión se comparte el enlace manualmente; no se envió un correo.")
    return redirect(f"/manage/{rid}/team")

@router.post("/manage/{rid}/team/{member_id}/revoke")
async def revoke(request: Request,rid: int,member_id: int):
    await form_data(request)
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno"]);authorize(db,user,rid,True)
        member=db.get(Membership,member_id)
        if not member or member.restaurant_id!=rid:raise HTTPException(404,"Acceso no encontrado.")
        member.active=False
        worker=db.get(User,member.user_id)
        db.execute(update(Invitation).where(Invitation.restaurant_id==rid,Invitation.email==worker.email).values(used=True))
        db.commit()
    notice(request,"Acceso revocado. El trabajador ya no podrá abrir este restaurante.")
    return redirect(f"/manage/{rid}/team")
