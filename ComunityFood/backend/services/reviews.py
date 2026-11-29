"""Lecturas, indicadores y serialización. El caller debe autorizar el restaurante."""
from collections import Counter
from datetime import timezone,timedelta
from sqlalchemy import select, func
from backend.models.entities import Review, User

def review_dict(review, author=None):
    return dict(id=review.id, restaurant_id=review.restaurant_id,
                client_id=review.client_id, author=author or "Cliente",
                stars=review.stars, comment=review.comment, version=review.version,
                created=review.created.replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=-5))).strftime("%d/%m/%Y %H:%M"),
                date=review.created.replace(tzinfo=timezone.utc).astimezone(timezone(timedelta(hours=-5))).strftime("%Y-%m-%d"),
                response=review.response, state="Respondida" if review.response is not None else "Pendiente",
                sentiment=review.sentiment, score=review.sentiment_score,
                edited=review.edited is not None)

def read_reviews(db, restaurant_id):
    return [review_dict(r, name) for r,name in db.execute(
        select(Review, User.name).join(User, User.id==Review.client_id)
        .where(Review.restaurant_id==restaurant_id).order_by(Review.id.desc()))]

def indicators(rows):
    counts=Counter(r["sentiment"] for r in rows if r["sentiment"])
    analyzed=sum(counts.values())
    total=len(rows)
    return dict(total=total, pending=sum(r["response"] is None for r in rows),
                average=round(sum(r["stars"] for r in rows)/total,1) if total else None,
                analyzed=analyzed, missing=total-analyzed, counts=dict(counts),
                positive=round(counts["positive"]*100/analyzed) if analyzed else 0,
                neutral=round(counts["neutral"]*100/analyzed) if analyzed else 0,
                negative=round(counts["negative"]*100/analyzed) if analyzed else 0)

def restaurant_stats(db, restaurants):
    out=[]
    for r in restaurants:
        count, average=db.execute(select(func.count(Review.id), func.avg(Review.stars)).where(Review.restaurant_id==r.id)).one()
        out.append(dict(id=r.id,name=r.name,cuisine=r.cuisine,district=r.district,
                        address=r.address,description=r.description,image=r.image,active=r.active,
                        count=count,average=round(average,1) if average else None))
    return out
