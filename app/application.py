from fastapi import FastAPI, HTTPException,File, UploadFile, Depends, Form
from app.schema import PostCreate, PostResponse, UserRead, UserCreate, UserUpdate
from app.db import Post, create_db_and_tables, get_async_session, User
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from sqlalchemy import select
from app.images import imagekit
from imagekitio.models.UploadFileRequestOptions import UploadFileRequestOptions
import shutil
import os
import uuid
import tempfile
from app.users import current_active_user, fastapi_users, auth_backend


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)

app.include_router(fastapi_users.get_auth_router(auth_backend),prefix="/auth/jwt", tags=["auth"])
app.include_router(fastapi_users.get_register_router(UserRead, UserCreate), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_users_router(UserRead, UserUpdate), prefix="/users", tags=["users"])
app.include_router(fastapi_users.get_reset_password_router(), prefix="/auth", tags=["auth"])
app.include_router(fastapi_users.get_verify_router(UserRead), prefix="/auth", tags=["auth"])

@app.post("/upload")
async def upload_post(
    file : UploadFile = File(...), 
    caption: str = Form(""),
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session)
):    

    temp_file_path = None

    try:
        suffix = os.path.splitext(file.filename)[1] if file.filename else ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)

        with open(temp_file_path, 'rb') as file_to_upload:
            upload_result = imagekit.upload_file(
               file=file_to_upload,
               file_name=file.filename or "upload.jpg",
               options=UploadFileRequestOptions(
                  use_unique_file_name=True,
                  tags=["backend_upload"]
                )
            )
        
             
        file_url = getattr(upload_result, "url", None) 
        file_name = getattr(upload_result, "name", None)

        
        post = Post(
            user_id=user.id,
            caption=caption,
            url=file_url,
            file_type="video" if file.content_type and file.content_type.startswith("video/") else "image",
            file_name=file_name
            )
        session.add(post)
        await session.commit()
        await session.refresh(post)
        return post
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)
        await file.close()                




@app.get("/feed")
async def get_feed(
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    posts = [row[0] for row in result.all()]

    result = await session.execute(select(User))
    users = [row[0] for row in result.all()]
    user_dict = {u.id: u.email for u in users} 
    
    post_data = []
    for post in posts:
        post_data.append(
           {
              "id": post.id,
              "user_id": str(post.user_id),
              "caption": post.caption,
              "url": post.url,
              "file_type": post.file_type,
              "file_name": post.file_name,
              "created_at": post.created_at.isoformat(),
              "is_owner": post.user_id == user.id,
              "email":  user_dict.get(post.user_id, "Unknown") 
           }
        )

    return {"posts": post_data} 

@app.delete("/posts/{post_id}")
async def delete_post(
    post_id: str,
    user: User = Depends(current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    try:
        post_uuid = uuid.UUID(post_id)

        result = await session.execute(select(Post).where(Post.id == post_uuid))
        post = result.scalars().first()
    
        if not post:
           raise HTTPException(status_code=404, detail="Post not found")
        
        if str(post.user_id) != str(user.id):
           raise HTTPException(status_code=403, detail="Not authorized to delete this post")
    
        await session.delete(post)
        await session.commit()
    
        return {"detail": "Post deleted successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
