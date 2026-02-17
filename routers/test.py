from fastapi import APIRouter , Depends, HTTPException
from models import Test_Users
from database import sessionLocal
from sqlalchemy.orm import Session
from typing import Annotated
from starlette import status
from pydantic import BaseModel, Field
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone


router = APIRouter(
    prefix='/test_auth',
    tags=['test_auth']
)

#Creating Database Dependency
def get_db():
    db = sessionLocal()
    try:
        yield db
    finally:
        db.close()
db_dependency = Annotated[Session, Depends(get_db)]

becrypt_context = CryptContext(schemes=['bcrypt'], deprecated = 'auto')
oauth2_bearer = OAuth2PasswordBearer(tokenUrl='/test_auth/token')

#Authenticate Users
def authenticate_user(username: str, password:str, db):
    user = db.query(Test_Users).filter(Test_Users.username == username).first()
    if not user:
        return False
    if not becrypt_context.verify(password, user.hashed_password):
        return False
    return user
SECRET_KEY = 'b197daa265a070e3a826a39c186d3555982f117b4799be36b492e77e7221b3a8'
ALGORITHM = 'HS256'

#Creating Access Token
def create_access_token(username:str, user_id: int, expires_delta = timedelta):
    encode = {'sub': username, 'id': user_id}
    expire = datetime.now(timezone.utc) + expires_delta
    encode.update({'exp':expire})
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)

#Getting current user and sending the token to endpoints for authorization
async def get_current_user(token: Annotated[str, Depends(oauth2_bearer)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms = [ALGORITHM])
        username: str = payload.get('sub')
        user_id: int = payload.get('id')

        if username is None or user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate user.')
        return {'username': username, 'id': user_id}
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate user.')

user_dependency = Annotated[dict, Depends(get_current_user)]

# Class Section

class CreateUserRequest(BaseModel):

    email : str
    username : str
    first_name : str
    last_name : str
    password : str
    is_active: bool
    role : str

class UpdateUserRequest(BaseModel):
    role:str

#Get All Users
@router.get("/", status_code=status.HTTP_200_OK)
async def get_user(db: db_dependency):
    return db.query(Test_Users).all()

class Token(BaseModel):
    access_token : str
    token_type: str

#Get Users By User ID
@router.get("/get_user/{user_id}", status_code=status.HTTP_200_OK)
async def get_user_by_id(db:db_dependency, user_id):
    user_model = db.query(Test_Users).filter(Test_Users.id == user_id).first()
    if not user_id:
        return HTTPException(status_code=404, detail="UserId not Found")
    return user_model

#Create Users
@router.post("/create_users", status_code=status.HTTP_201_CREATED)
async def craete_user(db:db_dependency, create_user_request : CreateUserRequest):
    create_user_model = Test_Users(
        email = create_user_request.email,
        username = create_user_request.username,
        first_name = create_user_request.first_name,
        last_name = create_user_request.last_name,
        role = create_user_request.role,
        hashed_password = becrypt_context.hash(create_user_request.password),
        is_active = False
    )
    db.add(create_user_model)
    db.commit()

#Update Role using UserID
@router.put("/update_user/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_user(user_dep: user_dependency, db: db_dependency, update_user_request: UpdateUserRequest):
    if user_dep is None:
        raise HTTPException(status_code=404, detail="Authentication Failed")

    user = db.query(Test_Users).filter(Test_Users.id == user_dep.get("id")).first()
    # if user is None:
    #     raise HTTPException(status_code=404, detail="User ID not found !!")
    
    user.role = update_user_request.role
    db.commit()

#Delete Users
@router.delete("/delete_user/{username}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(username:str, db: db_dependency ):
    user = db.query(Test_Users).filter(Test_Users.username == username).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found !!")
    db.delete(user)
    db.commit()

#Token
@router.post("/token", response_model = Token)
async def login_for_access_token(form_data: Annotated [OAuth2PasswordRequestForm, Depends()], db: db_dependency):
    user = authenticate_user(form_data.username, form_data.password, db)
    if not user:
        raise HTTPException(status_code= status.HTTP_401_UNAUTHORIZED, detail= "Could not validate user.")
    
    token = create_access_token(user.username, user.id, timedelta(minutes=20))
    return {'access_token':token, 'token_type': 'bearer'}

