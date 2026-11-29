"""Punto de entrada: uvicorn backend.main:app --port 8000"""
from pathlib import Path
import os,secrets
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.templating import Jinja2Templates
from dotenv import load_dotenv
from backend.database import setup_database,ROOT
from backend.services.security import Throttle
from backend.services.pages import render
from backend.routes import auth,client,management,intelligence

def create_app(database_url=None,testing=False,demo=False):
    if not testing:
        load_dotenv(ROOT/".env")
    production=os.getenv("APP_ENV","local")=="production"
    secret=os.getenv("SECRET_KEY")
    if not secret:
        if production:raise RuntimeError("Configura SECRET_KEY en producción.")
        path=ROOT/"data"/".session_secret";path.parent.mkdir(exist_ok=True)
        if not path.exists():path.write_text(secrets.token_hex(32),encoding="utf-8")
        secret=path.read_text(encoding="utf-8").strip()
    app=FastAPI(title="ComunityFood",docs_url=None,redoc_url=None)
    app.add_middleware(SessionMiddleware,secret_key=secret,https_only=production,same_site="lax",max_age=8*3600)
    engine,session_factory=setup_database(database_url or os.getenv("DATABASE_URL"))
    app.state.engine=engine;app.state.Session=session_factory;app.state.throttle=Throttle()
    app.state.model=os.getenv("GEMINI_MODEL","gemini-2.5-flash")
    app.state.api_key_configured=bool(os.getenv("GOOGLE_API_KEY"))
    app.state.templates=Jinja2Templates(directory=str(ROOT/"frontend/templates"))
    app.state.templates.env.globals["sentiment_name"]=lambda s:{"positive":"Positiva","neutral":"Neutral","negative":"Negativa"}.get(s,"Sin analizar")
    app.mount("/static",StaticFiles(directory=str(ROOT/"frontend/static")),name="static")
    if demo:
        from backend.services.seed import seed
        with session_factory() as db:seed(db)
    for router in (auth.router,client.router,management.router,intelligence.router):
        app.include_router(router)

    @app.middleware("http")
    async def security_headers(request:Request,call_next):
        try:
            size=int(request.headers.get("content-length","0") or 0)
        except ValueError:
            size=64001
        if size>64000:
            return JSONResponse({"error":"Formulario demasiado grande."},status_code=413)
        response=await call_next(request)
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="same-origin"
        response.headers["X-Frame-Options"]="DENY"
        response.headers["Cache-Control"]="no-store"
        return response

    @app.exception_handler(ValueError)
    async def invalid(request,exc):
        with session_factory() as db:
            response=render(request,"error.html",db,code=400,message=str(exc))
            response.status_code=400
            return response

    @app.exception_handler(HTTPException)
    async def http_error(request,exc):
        if request.url.path.endswith("/ask"):
            return JSONResponse({"error":exc.detail},status_code=exc.status_code)
        if exc.status_code==401:
            from backend.services.pages import redirect
            return redirect("/login")
        with session_factory() as db:
            response=render(request,"error.html",db,code=exc.status_code,message=exc.detail)
            response.status_code=exc.status_code
            return response

    @app.get("/health")
    def health():
        return {"status":"ok"}
    return app

app=create_app()
