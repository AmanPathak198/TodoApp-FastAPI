from fastapi import FastAPI
import models
from models import Todos
from database import engine
from routers import todo, auth, test
app = FastAPI()


#Creation on database

models.Base.metadata.create_all(bind = engine)

app.include_router(auth.router)
app.include_router(todo.router)
app.include_router(test.router)


