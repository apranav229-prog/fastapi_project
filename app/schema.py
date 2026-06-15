from pydantic import BaseModel
from fastapi_users import schemas
import uuid


class PostCreate(BaseModel):
    Caption: str
    Image_content:str
    Author: str

class PostResponse(BaseModel):
    id: int
    Caption: str
    Image_content:str
    Author: str

class UserRead(schemas.BaseUser[uuid.UUID]):
    pass

class UserCreate(schemas.BaseUserCreate):
    pass    

class UserUpdate(schemas.BaseUserUpdate):
    pass

