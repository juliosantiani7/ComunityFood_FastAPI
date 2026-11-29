import secrets
from fastapi.responses import RedirectResponse
from backend.services.security import allowed_restaurants

def redirect(path):
    return RedirectResponse(path, status_code=303)

def render(request, template, db, user=None, **values):
    if "csrf" not in request.session:
        request.session["csrf"]=secrets.token_hex(24)
    context=dict(u=user, csrf=request.session["csrf"],
                 notice=request.session.pop("notice",None),
                 nav=values.pop("nav","home"),
                 locals=allowed_restaurants(db,user) if user else [],
                 selected=None, title="ComunityFood")
    context.update(values)
    return request.app.state.templates.TemplateResponse(request=request,name=template,context=context)
