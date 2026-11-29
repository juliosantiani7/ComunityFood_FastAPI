from backend.services.clock import utc_now
import hashlib
import re
from datetime import datetime,timedelta
import pytest
from starlette.testclient import TestClient
from sqlalchemy import select
from backend.main import create_app
from backend.models.entities import User,Restaurant,Review,Membership,Invitation
from backend.services.reviews import indicators
from backend.ai.agent import make_tools

@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY",raising=False)
    return create_app("sqlite:///"+str(tmp_path/"test.db"),testing=True,demo=True)

def token(client,path="/login"):
    r=client.get(path)
    match=re.search(r'name="csrf" value="([^"]+)"',r.text)
    assert match,r.text[:200]
    return match[1]

def post(client,path,data=None,origin="/login",**kwargs):
    data=dict(data or {})
    data["csrf"]=token(client,origin)
    return client.post(path,data=data,**kwargs)

def login(app,email,role):
    c=TestClient(app)
    r=post(c,"/login",{"email":email,"role":role,"password":"Comunity2026!"})
    assert r.status_code==200,r.text[:400]
    assert "/login" not in str(r.url)
    return c

def customer(app):
    return login(app,"cliente@demo.test","cliente")

def owner(app):
    return login(app,"dueno@demo.test","dueno")

def worker(app):
    return login(app,"trabajador@demo.test","trabajador")

def test_customer_owner_round_trip(app):
    c=customer(app);o=owner(app)
    assert "La Buena Mesa" in c.get("/restaurants?q=buena").text
    assert "Sushi Norte" not in c.get("/restaurants?q=buena").text
    r=post(c,"/restaurants/1/reviews",{"stars":"5","comment":"Buena comida, cobro duplicado."},origin="/restaurants/1")
    assert "Publicaste tu reseña." in r.text
    post(c,"/restaurants/1/reviews",{"stars":"1","comment":"Segundo intento."},origin="/restaurants/1")
    with app.state.Session() as db:
        rows=list(db.scalars(select(Review).where(Review.client_id==1,Review.restaurant_id==1,Review.response==None)))
        assert len(rows)==1;rid=rows[0].id;version=rows[0].version
    assert "Buena comida, cobro duplicado." in o.get("/manage/1/reviews").text
    r=post(o,f"/manage/1/reviews/{rid}/reply",{"version":version,"response":"Gracias, revisaremos el cobro."},origin="/manage/1/reviews")
    assert r.status_code==200
    assert "Gracias, revisaremos el cobro." in c.get("/my-reviews").text
    assert "Publicaste tu reseña." in post(c,"/restaurants/1/reviews",{"stars":"4","comment":"Nueva visita."},origin="/restaurants/1").text

def test_edit_invalidates_sentiment_and_stale_reply(app):
    c=customer(app);o=owner(app)
    post(c,"/restaurants/1/reviews",{"stars":"5","comment":"Buen servicio."},origin="/restaurants/1")
    with app.state.Session() as db:
        r=db.scalar(select(Review).where(Review.client_id==1,Review.response==None))
        rid=r.id;v=r.version;r.sentiment="positive";db.commit()
    assert post(c,f"/my-reviews/{rid}/edit",{"version":v,"stars":1,"comment":"Me equivoqué, me cobraron de más."},origin="/my-reviews").status_code==200
    assert post(o,f"/manage/1/reviews/{rid}/reply",{"version":v,"response":"Respuesta obsoleta."},origin="/manage/1/reviews").status_code==409
    with app.state.Session() as db:
        r=db.get(Review,rid);assert r.sentiment is None and r.response is None
    assert post(c,f"/my-reviews/{rid}/delete",{"version":v+1},origin="/my-reviews").status_code==200

def test_locked_history_and_user_identity(app):
    c=customer(app)
    with app.state.Session() as db:
        answered=db.scalar(select(Review).where(Review.client_id==1,Review.response!=None))
        id=answered.id;version=answered.version
    assert post(c,f"/my-reviews/{id}/delete",{"version":version},origin="/my-reviews").status_code==409
    assert post(c,f"/my-reviews/{id}/edit",{"version":version,"stars":2,"comment":"Cambiar historial"},origin="/my-reviews").status_code==409
    assert post(c,"/my-reviews/1/delete",{"version":1},origin="/my-reviews").status_code==409

def test_tenant_permissions_and_role_access(app):
    o=owner(app);w=worker(app);c=customer(app)
    assert o.get("/dashboard?rid=3").status_code==403
    assert o.get("/manage/3/reviews").status_code==403
    assert post(o,"/manage/1/reviews/5/reply",{"version":1,"response":"Cambiar local ajeno."},origin="/manage/1/reviews").status_code==409
    assert c.get("/dashboard").status_code==403
    assert w.get("/manage/restaurants").status_code==403
    assert w.get("/manage/1/team").status_code==403
    assert w.get("/dashboard?rid=2").status_code==403
    assert w.get("/dashboard?rid=1").status_code==200

def test_invitation_single_use_wrong_code_and_revocation(app):
    o=owner(app)
    r=post(o,"/manage/1/team/invite",{"email":"nueva@demo.test"},origin="/manage/1/team")
    link=re.search(r'data-invite-link href="([^"]+)"',r.text)[1]
    raw=link.split("token=")[1]
    c=TestClient(app)
    assert c.get("/invitation?token=12345").status_code==400
    r=post(c,"/invitation",{"token":raw,"name":"Nueva colaboradora","password":"Prueba2026!"},origin=link)
    assert "Invitación aceptada" in r.text
    assert c.get(link).status_code==400
    post(c,"/login",{"email":"nueva@demo.test","password":"Prueba2026!","role":"trabajador"})
    assert c.get("/manage/1/reviews").status_code==200
    with app.state.Session() as db:
        uid=db.scalar(select(User.id).where(User.email=="nueva@demo.test"))
        mid=db.scalar(select(Membership.id).where(Membership.user_id==uid))
    post(o,f"/manage/1/team/{mid}/revoke",origin="/manage/1/team")
    assert c.get("/manage/1/reviews").status_code==403
    assert "No tienes restaurantes autorizados" in c.get("/dashboard").text

def test_invitation_existing_worker_needs_password_and_expires(app):
    o=owner(app)
    r=post(o,"/manage/2/team/invite",{"email":"trabajador@demo.test"},origin="/manage/2/team")
    link=re.search(r'data-invite-link href="([^"]+)"',r.text)[1]
    raw=link.split("token=")[1];c=TestClient(app)
    assert post(c,"/invitation",{"token":raw,"name":"Intruso","password":"Incorrecta2026"},origin=link).status_code==400
    with app.state.Session() as db:
        inv=db.scalar(select(Invitation).where(Invitation.token_hash==hashlib.sha256(raw.encode()).hexdigest()))
        assert not inv.used
        inv.expires=utc_now()-timedelta(hours=1);db.commit()
    assert c.get(link).status_code==400

def test_register_rejects_worker_and_honors_owner(app):
    c=TestClient(app)
    data={"name":"Nueva","email":"nueva@prueba.test","role":"trabajador","password":"Prueba2026!"}
    assert post(c,"/register",data,origin="/register").status_code==400
    data["role"]="dueno"
    assert post(c,"/register",data,origin="/register").status_code==200
    post(c,"/login",{"email":data["email"],"password":data["password"],"role":"dueno"})
    r=post(c,"/manage/restaurants",{"name":"Nuevo local","cuisine":"Criolla","district":"Lima","address":"Prueba 123","description":"Local de prueba."},origin="/manage/restaurants")
    assert "Nuevo local" in r.text
    assert "La Buena Mesa" not in r.text

def test_csrf_and_validation(app):
    c=customer(app)
    assert c.post("/restaurants/1/reviews",data={"stars":"5","comment":"Sin token"}).status_code==400
    assert post(c,"/restaurants/1/reviews",{"stars":"9","comment":"Invalida"},origin="/restaurants/1").status_code==400
    assert post(c,"/restaurants/1/reviews",{"stars":"5","comment":""},origin="/restaurants/1").status_code==400
    r=post(c,"/restaurants/1/reviews",{"stars":"5","comment":"<script>alert('x')</script>"},origin="/restaurants/1")
    assert "&lt;script&gt;" in r.text and "<script>alert" not in r.text

def test_ai_tools_are_scoped_and_revoke_live(app):
    tools=make_tools(app.state.Session,3,1)
    assert all(r["id"] in [1,2] for r in tools[0]("pendientes")["resenas"])
    assert tools[1]()["indicadores"]["analyzed"]==0
    with app.state.Session() as db:
        m=db.scalar(select(Membership).where(Membership.user_id==3));m.active=False;db.commit()
    with pytest.raises(Exception) as e:tools[0]("todas")
    assert e.value.status_code==403
    with pytest.raises(Exception):make_tools(app.state.Session,2,3)[0]("todas")

def test_no_fake_ai_when_key_missing(app):
    o=owner(app)
    r=post(o,"/manage/1/ask",{"question":"Qué quejas hay?"},origin="/manage/1/ai")
    assert r.status_code==503
    assert "GOOGLE_API_KEY" in r.json()["error"]
    assert indicators([])["total"]==0
    assert indicators([{"response":None,"stars":5,"sentiment":None}])["missing"]==1

def test_routes_and_search_can_render(app):
    c=customer(app);o=owner(app)
    for route in ["/home","/restaurants","/my-reviews","/restaurants/1","/profile"]:
        assert c.get(route).status_code==200,route
    for route in ["/dashboard","/manage/restaurants","/manage/1/reviews?state=Pendiente","/manage/1/reviews?sentiment=none&stars=5","/manage/1/team","/manage/1/ai"]:
        assert o.get(route).status_code==200,route
