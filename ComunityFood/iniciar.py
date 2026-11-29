"""Arranque local. Crea únicamente datos ficticios si la base está vacía."""
import uvicorn
from backend.main import app
from backend.services.seed import seed

if __name__=="__main__":
    with app.state.Session() as db:
        seed(db)
    print("\nComunityFood: http://127.0.0.1:8000\n")
    uvicorn.run(app,host="127.0.0.1",port=8000)
