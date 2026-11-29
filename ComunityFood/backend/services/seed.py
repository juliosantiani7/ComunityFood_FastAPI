from backend.services.clock import utc_now
"""Datos ficticios, creados una sola vez con el iniciador local."""
from datetime import datetime, timedelta
from sqlalchemy import select
from backend.models.entities import User, Restaurant, Review, Membership
from backend.services.security import hash_password

def seed(db):
    if db.scalar(select(User.id).limit(1)):
        return
    pw="Comunity2026!"
    users=[
        User(id=1,name="Juan Pérez",email="cliente@demo.test",role="cliente",password_hash=hash_password(pw)),
        User(id=2,name="María González",email="dueno@demo.test",role="dueno",password_hash=hash_password(pw)),
        User(id=3,name="Carlos López",email="trabajador@demo.test",role="trabajador",password_hash=hash_password(pw)),
        User(id=4,name="Andrea Ruiz",email="otro@demo.test",role="dueno",password_hash=hash_password(pw)),
        User(id=5,name="Ana Torres",email="ana@demo.test",role="cliente",password_hash=hash_password(pw)),
        User(id=6,name="Diego Salas",email="diego@demo.test",role="cliente",password_hash=hash_password(pw)),
    ]
    db.add_all(users);db.flush()
    db.add_all([
        Restaurant(id=1,owner_id=2,name="La Buena Mesa",cuisine="Peruana",district="La Molina",address="Av. Los Sabores 125 — dirección ficticia",description="Sabores peruanos, platos de casa y un espacio para compartir.",image="hero.png"),
        Restaurant(id=2,owner_id=2,name="Sushi Norte",cuisine="Japonesa",district="Surco",address="Calle del Parque 240 — dirección ficticia",description="Makis y una carta para descubrir nuevos sabores.",image="sushi.png"),
        Restaurant(id=3,owner_id=4,name="Burger House",cuisine="Hamburguesas",district="Miraflores",address="Av. del Sol 320 — dirección ficticia",description="Hamburguesas preparadas al momento.",image="burger.png"),
        Restaurant(id=4,owner_id=4,name="Pizzería Italia",cuisine="Italiana",district="San Borja",address="Calle Olivos 180 — dirección ficticia",description="Pizzas al horno y sabores para compartir.",image="pizza.png"),
    ]);db.flush()
    db.add(Membership(restaurant_id=1,user_id=3,active=True))
    for rid,uid,stars,comment,reply,days in [
        (1,5,5,"La comida estuvo buena, pero me cobraron dos veces.",None,0),
        (1,6,3,"Esperé cuarenta minutos para recibir el pedido.",None,1),
        (1,1,5,"Excelente atención y lomo saltado muy rico.","Gracias por visitarnos, Juan.",3),
        (2,5,4,"Los makis estaban buenos y nos atendieron rápido.",None,0),
        (3,6,2,"La hamburguesa llegó fría.",None,1),
    ]:
        db.add(Review(restaurant_id=rid,client_id=uid,stars=stars,comment=comment,
                      response=reply,response_at=utc_now() if reply else None,
                      responder_id=2 if reply else None,created=utc_now()-timedelta(days=days)))
    db.commit()
