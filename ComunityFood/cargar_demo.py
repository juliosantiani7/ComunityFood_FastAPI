"""Carga opcional de datos FICTICIOS de exposición. No importa backend.main.

En Render: LOAD_DEMO_DATA=1 y DEMO_PASSWORD (12 a 128 caracteres).
Start: python cargar_demo.py && uvicorn backend.main:app --host 0.0.0.0 --port $PORT
Después de cargar, quitar el prefijo y ambas variables. No borra ni actualiza datos.
"""
import os
from datetime import datetime, timedelta

from sqlalchemy import DateTime, String, select
from sqlalchemy.orm import Mapped, mapped_column
from dotenv import load_dotenv
from backend.database import ROOT, setup_database
from backend.models.entities import Base, User, Restaurant, Membership, Review
from backend.services.clock import utc_now
from backend.services.security import hash_password


class DemoLoad(Base):
    __tablename__ = "comunityfood_demo_loads"
    name: Mapped[str] = mapped_column(String(80), primary_key=True)
    loaded_at: Mapped[datetime] = mapped_column(DateTime)


DEMO_ID = "exposicion_v1"
CUSTOMERS = [
    ("Juan Pérez", "cliente"), ("Ana Torres", "ana"),
    ("Diego Salas", "diego"), ("Lucía Rojas", "lucia"),
    ("Valeria Díaz", "valeria"), ("José Ramos", "jose"),
    ("Camila Flores", "camila"), ("Luis Castillo", "luis"),
    ("Sofía Mendoza", "sofia"), ("Pedro Vega", "pedro"),
    ("Elena Ruiz", "elena"), ("Mateo León", "mateo"),
]

# local, cliente, estrellas, comentario, días atrás, respuesta opcional
REVIEWS = [
    (0,"ana",5,"El lomo saltado estuvo delicioso, pero el mismo consumo aparece cobrado dos veces en mi tarjeta.",0,None),
    (0,"diego",2,"El pescado tenía un olor extraño. Dejé de comer y solicito que revisen lo ocurrido.",0,None),
    (0,"lucia",3,"Esperamos cincuenta minutos para recibir dos platos; nadie explicó la demora.",1,None),
    (0,"valeria",4,"Buena comida, pero el pedido tardó cuarenta y cinco minutos.",2,None),
    (0,"jose",2,"Pedí el plato sin maní por una alergia y llegó con maní. No lo consumí.",1,None),
    (0,"camila",5,"La atención de Rosa fue excelente y el ají de gallina estuvo delicioso.",0,None),
    (0,"luis",4,"Porciones generosas y buena atención, aunque la música estaba muy alta.",3,None),
    (0,"sofia",1,"Me cobraron una bebida que no pedí y todavía espero que revisen la cuenta.",2,None),
    (0,"pedro",3,"El arroz con pollo llegó frío y tuvimos que pedir que lo calentaran.",1,None),
    (0,"elena",5,"Excelente lomo saltado. Volvería con mi familia.",0,None),
    (0,"mateo",4,"El local es agradable; sería útil que indicaran mejor las opciones vegetarianas.",2,None),
    (0,"cliente",5,"Muy buena atención durante nuestra visita anterior.",9,"Gracias por compartir tu experiencia. Esperamos recibirte nuevamente."),
    (0,"lucia",4,"La comida estuvo rica, pero tardaron mucho en traer la cuenta.",12,"Gracias por avisarnos; revisaremos el proceso de atención."),
    (0,"valeria",3,"En una visita anterior esperamos cuarenta minutos por el pedido.",15,"Gracias por el comentario; revisaremos los tiempos del servicio."),
    (0,"ana",5,"El ceviche estuvo muy bueno y el personal fue amable.",10,"Gracias por tu visita y por tu comentario."),
    (0,"diego",4,"Buen menú y porciones adecuadas.",14,"Gracias por compartir tu experiencia."),
    (0,"camila",5,"La causa limeña fue lo mejor de nuestra visita.",8,"Gracias por recomendarnos."),
    (0,"elena",4,"Buena comida para compartir en familia.",16,"Gracias por visitarnos."),
    (1,"ana",5,"Los makis estuvieron frescos y la atención fue rápida.",1,None),
    (1,"diego",2,"El pedido demoró una hora y llegó incompleto.",0,None),
    (1,"lucia",4,"Buenas opciones vegetarianas, aunque faltaba una salsa.",2,None),
    (1,"camila",5,"Nos explicaron los ingredientes con mucha paciencia.",3,None),
    (1,"elena",3,"La música estaba demasiado alta para conversar.",1,None),
    (1,"cliente",4,"Los makis nos gustaron en nuestra visita anterior.",9,"Gracias por compartir tu opinión."),
    (2,"diego",2,"La hamburguesa llegó fría y las papas estaban blandas.",1,None),
    (2,"sofia",5,"Excelente hamburguesa y buena relación entre precio y porción.",0,None),
    (2,"pedro",3,"Esperamos treinta minutos pese a que había pocas mesas.",2,None),
    (2,"elena",4,"Nos atendieron bien durante la visita.",8,"Gracias por visitarnos."),
    (3,"ana",5,"La pizza al horno estuvo deliciosa y llegó rápido.",1,None),
    (3,"mateo",2,"La pizza llegó con un ingrediente diferente del que pedimos.",0,None),
]


def load_demo(db, password):
    """Una transacción; al repetirse conserva también respuestas y ediciones."""
    if not 12 <= len(password) <= 128:
        raise ValueError("DEMO_PASSWORD debe contener entre 12 y 128 caracteres.")
    with db.begin():
        if db.bind.dialect.name == "postgresql":
            from sqlalchemy import text
            db.execute(text("SELECT pg_advisory_xact_lock(619042026)"))
        if db.get(DemoLoad, DEMO_ID):
            return False
        specs = [("María González","dueno","dueno"),
                 ("Carlos López","trabajador","trabajador"),
                 ("Andrea Ruiz","otro","dueno")]
        specs += [(name, alias, "cliente") for name, alias in CUSTOMERS]
        emails = [f"{alias}@demo.test" for _, alias, _ in specs]
        if db.scalar(select(User.id).where(User.email.in_(emails)).limit(1)):
            raise ValueError("Ya existe una cuenta @demo.test de esta muestra. Se canceló la carga sin cambiar datos; revisa antes de continuar.")
        users = {}
        for name, alias, role in specs:
            user = User(name=name,email=f"{alias}@demo.test",role=role,
                        password_hash=hash_password(password))
            db.add(user)
            users[alias] = user
        db.flush()
        locals_ = []
        for owner, name, cuisine, district, image in [
            ("dueno","La Buena Mesa","Peruana","La Molina","hero.png"),
            ("dueno","Sushi Norte","Japonesa","Surco","sushi.png"),
            ("otro","Burger House","Hamburguesas","Miraflores","burger.png"),
            ("otro","Pizzería Italia","Italiana","San Borja","pizza.png"),
        ]:
            local = Restaurant(owner_id=users[owner].id,name=name,cuisine=cuisine,
                district=district,address="Dirección ficticia para exposición",
                description="Restaurante FICTICIO de demostración académica de ComunityFood.",image=image)
            db.add(local)
            locals_.append(local)
        db.flush()
        db.add(Membership(restaurant_id=locals_[0].id,user_id=users["trabajador"].id,active=True))
        now = utc_now()
        for local_idx, alias, stars, comment, days, response in REVIEWS:
            local = locals_[local_idx]
            created = now - timedelta(days=days,hours=2)
            db.add(Review(restaurant_id=local.id,client_id=users[alias].id,
                stars=stars,comment=comment,created=created,response=response,
                response_at=created+timedelta(hours=1) if response else None,
                responder_id=local.owner_id if response else None))
        db.add(DemoLoad(name=DEMO_ID,loaded_at=now))
    return True


def main():
    load_dotenv(ROOT / ".env")
    if os.getenv("LOAD_DEMO_DATA") != "1":
        print("Carga demo desactivada. No se modificaron datos.")
        return 0
    if not os.getenv("DATABASE_URL"):
        print("Falta DATABASE_URL. No se intentará usar una base local por accidente.")
        return 1
    engine = None
    try:
        engine, factory = setup_database(os.environ["DATABASE_URL"])
        with factory() as db:
            created = load_demo(db, os.getenv("DEMO_PASSWORD", ""))
        print("Demo lista: 15 cuentas, 4 restaurantes y 30 reseñas FICTICIAS."
              if created else "La demo ya estaba cargada; no se cambiaron datos.")
        return 0
    except ValueError as exc:
        print(str(exc))
        return 1
    except Exception:
        print("No se pudo cargar la demo. Comprueba la conexión y el esquema de la base; no se mostraron credenciales.")
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
