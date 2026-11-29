from backend.services.clock import utc_now
from datetime import datetime
import unicodedata
from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import select, update, delete
from sqlalchemy.exc import IntegrityError
from backend.models.entities import User, Restaurant, Review
from backend.services.security import current_user, form_data, field, notice
from backend.services.pages import render, redirect
from backend.services.reviews import restaurant_stats, read_reviews, review_dict

router=APIRouter()
def normalized(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(c))

@router.get("/home")
def home(request: Request):
    with request.app.state.Session() as db:
        user=current_user(request,db)
        if user.role!="cliente":return redirect("/dashboard")
        restaurants=restaurant_stats(db,list(db.scalars(select(Restaurant).where(Restaurant.active==True).order_by(Restaurant.id))))
        return render(request,"home.html",db,user,restaurants=restaurants)

@router.get("/restaurants")
def restaurants_page(request: Request,q: str=""):
    with request.app.state.Session() as db:
        user=current_user(request,db,["cliente"])
        restaurants=restaurant_stats(db,[r for r in db.scalars(select(Restaurant).where(Restaurant.active==True)) if normalized(q[:120]) in normalized(r.name)])
        return render(request,"restaurants.html",db,user,restaurants=restaurants,q=q[:120],nav="restaurants")

@router.get("/restaurants/{rid}")
def detail(request: Request,rid: int):
    with request.app.state.Session() as db:
        user=current_user(request,db,["cliente"])
        local=db.get(Restaurant,rid)
        if not local:raise HTTPException(404,"No encontramos ese restaurante.")
        rows=read_reviews(db,rid)
        pending=next((r for r in rows if r["client_id"]==user.id and r["response"] is None),None)
        return render(request,"restaurant.html",db,user,restaurant=local,rows=rows,pending=pending,nav="restaurants")

@router.post("/restaurants/{rid}/reviews")
async def add_review(request: Request,rid: int):
    form=await form_data(request)
    comment=field(form,"comment",maximum=1000)
    try:stars=int(str(form.get("stars")))
    except (ValueError,TypeError):raise HTTPException(400,"Elige de una a cinco estrellas.")
    if stars not in range(1,6):raise HTTPException(400,"Elige de una a cinco estrellas.")
    with request.app.state.Session() as db:
        user=current_user(request,db,["cliente"]);local=db.get(Restaurant,rid)
        if not local or not local.active:raise HTTPException(404,"El restaurante no está disponible.")
        db.add(Review(client_id=user.id,restaurant_id=rid,stars=stars,comment=comment))
        try:db.commit();notice(request,"Publicaste tu reseña.")
        except IntegrityError:
            db.rollback();notice(request,"Ya tienes una reseña pendiente para este restaurante.")
    return redirect(f"/restaurants/{rid}")

@router.get("/my-reviews")
def my_reviews(request: Request):
    with request.app.state.Session() as db:
        user=current_user(request,db,["cliente"])
        rows=[]
        for review,name in db.execute(select(Review,Restaurant.name).join(Restaurant,Restaurant.id==Review.restaurant_id).where(Review.client_id==user.id).order_by(Review.id.desc())):
            row=review_dict(review,user.name);row["restaurant"]=name;rows.append(row)
        return render(request,"my_reviews.html",db,user,rows=rows,nav="reviews")

@router.post("/my-reviews/{review_id}/edit")
async def edit_review(request: Request,review_id: int):
    form=await form_data(request)
    comment=field(form,"comment",maximum=1000)
    try:stars=int(str(form.get("stars")));version=int(str(form.get("version")))
    except (ValueError,TypeError):raise HTTPException(400,"Revisa los valores del formulario.")
    if stars not in range(1,6):raise HTTPException(400,"La calificación debe ser de 1 a 5.")
    with request.app.state.Session() as db:
        user=current_user(request,db,["cliente"])
        result=db.execute(update(Review).where(Review.id==review_id,Review.client_id==user.id,Review.response==None,Review.version==version).values(
            comment=comment,stars=stars,edited=utc_now(),version=Review.version+1,sentiment=None,sentiment_score=None,sentiment_model=None))
        if not result.rowcount:raise HTTPException(409,"La reseña cambió, ya fue respondida o no pertenece a tu cuenta.")
        db.commit()
    notice(request,"Reseña actualizada. Su análisis anterior se descartó.")
    return redirect("/my-reviews")

@router.post("/my-reviews/{review_id}/delete")
async def delete_review(request: Request,review_id: int):
    form=await form_data(request)
    try:version=int(str(form.get("version")))
    except (ValueError,TypeError):raise HTTPException(400,"Versión no válida.")
    with request.app.state.Session() as db:
        user=current_user(request,db,["cliente"])
        result=db.execute(delete(Review).where(Review.id==review_id,Review.client_id==user.id,Review.response==None,Review.version==version))
        if not result.rowcount:raise HTTPException(409,"No puedes eliminar esta reseña: cambió o ya fue respondida.")
        db.commit()
    notice(request,"Eliminaste la reseña pendiente.")
    return redirect("/my-reviews")
