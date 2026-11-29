import asyncio
from fastapi import APIRouter,Request,HTTPException
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select,update
from backend.models.entities import Review
from backend.services.security import current_user,authorize,form_data,field,notice
from backend.services.reviews import read_reviews,indicators
from backend.services.pages import render,redirect

router=APIRouter()

@router.get("/manage/{rid}/ai")
def ai_page(request: Request,rid:int):
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno","trabajador"]);local=authorize(db,user,rid)
        rows=read_reviews(db,rid)
        return render(request,"ai.html",db,user,selected=local,nav="ai",stats=indicators(rows),
                      model=request.app.state.model,gemini_ready=request.app.state.api_key_configured)

@router.post("/manage/{rid}/sentiment")
async def analyze(request: Request,rid:int):
    await form_data(request)
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno","trabajador"]);authorize(db,user,rid)
        uid=user.id
        snapshot=[(r.id,r.version,r.comment) for r in db.scalars(select(Review).where(
            Review.restaurant_id==rid,Review.sentiment==None).order_by(Review.id).limit(25))]
    if not snapshot:
        notice(request,"Las reseñas actuales ya tienen análisis.")
        return redirect(f"/manage/{rid}/ai")
    from backend.ai.sentiment import classify,MODEL
    try:results=await run_in_threadpool(classify,[r[2] for r in snapshot])
    except RuntimeError as e:
        notice(request,str(e));return redirect(f"/manage/{rid}/ai")
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno","trabajador"]);authorize(db,user,rid)
        count=0
        for (id,version,_),result in zip(snapshot,results):
            changed=db.execute(update(Review).where(Review.id==id,Review.restaurant_id==rid,Review.version==version).values(
                sentiment=result["label"],sentiment_score=result["score"],sentiment_model=MODEL))
            count+=changed.rowcount
        db.commit()
    notice(request,f"DistilBERT analizó {count} reseñas. Si quedan pendientes de análisis, vuelve a pulsar.")
    return redirect(f"/manage/{rid}/ai")

@router.post("/manage/{rid}/ask")
async def query(request: Request,rid:int):
    form=await form_data(request)
    with request.app.state.Session() as db:
        user=current_user(request,db,["dueno","trabajador"]);authorize(db,user,rid);uid=user.id
    request.app.state.throttle.check(("ai",uid),limit=8,window=60)
    question=field(form,"question",maximum=1500)
    if not request.app.state.api_key_configured:
        return JSONResponse({"error":"Configura GOOGLE_API_KEY en tu archivo .env y reinicia el servidor. No pegues la clave en este chat."},status_code=503)
    from backend.ai.agent import ask
    try:
        result=await ask(question,request.app.state.Session,uid,rid,request.app.state.model)
        # La autorización también se vuelve a comprobar antes de devolver el texto.
        with request.app.state.Session() as db:
            user=current_user(request,db,["dueno","trabajador"]);authorize(db,user,rid)
        return result
    except RuntimeError as exc:
        return JSONResponse({"error":str(exc)},status_code=503)
    except asyncio.TimeoutError:
        return JSONResponse({"error":"El modelo tardó demasiado. Intenta una consulta más corta."},status_code=504)
    except HTTPException:
        raise
    except Exception:
        # No enviar trazas del proveedor, claves ni configuración al navegador.
        return JSONResponse({"error":"No se pudo completar la consulta. Revisa el modelo permitido, la clave, conexión y cuota de Google AI Studio."},status_code=502)
