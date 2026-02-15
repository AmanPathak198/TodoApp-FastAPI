from fastapi import APIRouter, FastAPI, Depends, HTTPException
import models
from models import Todos
from pydantic import BaseModel, Field
from starlette import status
from database import sessionLocal
from sqlalchemy.orm import Session
from typing import Annotated
from .auth import get_current_user

router = APIRouter()

class Todo_Request(BaseModel):
    title : str = Field(min_length=3)
    description : str = Field(min_length=3, max_length= 100)
    priority: int = Field(gt=0, lt=6)
    complete: bool

#creating Database Dependency
def get_db():
    db = sessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]


@router.get("/", status_code= status.HTTP_200_OK)
async def read_all(db: db_dependency):

    return db.query(Todos).all()

@router.get("/todo/{todo_id}", status_code=status.HTTP_200_OK)
async def read_todo_by_id(db:db_dependency, todo_id):
    todo_model = db.query(Todos).filter(Todos.id == todo_id).first()
    if todo_model is not None:
        return todo_model
    raise HTTPException(status_code= 401, detail="Todo not found")

#Post Request- Create todo
@router.post("/todo", status_code=status.HTTP_201_CREATED)
async def create_todo(db:db_dependency, todo_request: Todo_Request):
    todo_model = Todos(**todo_request.model_dump())
    db.add(todo_model)
    db.commit()
