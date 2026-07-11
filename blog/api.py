import datetime
import jwt
import logging
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.conf import settings
from ninja import NinjaAPI, Schema
from ninja.security import HttpBearer
from typing import List

logger = logging.getLogger(__name__)
api = NinjaAPI(title="Clean Blog API")

# --- СИСТЕМА JWT АВТОРИЗАЦИИ (БЕЗ СТОРОННИХ БИБЛИОТЕК) ---
class JWTAuth(HttpBearer):
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            return User.objects.get(id=payload["user_id"])
        except (jwt.ExpiredSignatureError, jwt.DecodeError, User.DoesNotExist):
            return None

# --- СХЕМЫ ВАЛИДАЦИИ (Pydantic / Ninja) ---
class RegisterSchema(Schema):  # <-- ДОБАВЛЕНО: Схема регистрации, которой не хватало
    username: str
    password: str

class AuthSchema(Schema):
    username: str
    password: str

class PostCreate(Schema):
    title: str
    content: str

class PostOut(Schema):
    id: int
    title: str
    content: str
    author_id: int

class CommentCreate(Schema):
    text: str

class CommentOut(Schema):
    id: int
    post_id: int
    author_id: int
    text: str

# --- ЭНДПОИНТЫ: АУТЕНТИФИКАЦИЯ ---
@api.post("/register", tags=["Auth"])
def register_user(request, data: RegisterSchema):
    if User.objects.filter(username=data.username).exists():
        return api.create_response(request, {"error": "Пользователь уже существует"}, status=400)
        
    user = User.objects.create_user(username=data.username, password=data.password)
    logger.info(f"New user registered: {user.username}")
    return {"success": True}

@api.post("/auth/token", tags=["Auth"])
def get_token(request, data: AuthSchema):
    user = authenticate(username=data.username, password=data.password)
    if not user:
        return api.create_response(request, {"detail": "Invalid credentials"}, status=401)
    
    # Генерируем классический JWT токен (используем timezone-aware или UTC корректно)
    payload = {
        "user_id": user.id,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
    }
    token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    logger.info(f"User logged in: {user.username}")
    return {"access": token}

# --- ЭНДПОИНТЫ: СТАТЬИ (CRUD) ---
@api.post("/posts", response=PostOut, auth=JWTAuth(), tags=["Posts"])
def create_post(request, data: PostCreate):
    from blog.models import Post
    post = Post.objects.create(title=data.title, content=data.content, author=request.auth)
    logger.info(f"Post created: {post.id} by {request.auth.username}")
    return post

@api.get("/posts", response=List[PostOut], tags=["Posts"])
def list_posts(request):
    from blog.models import Post
    return Post.objects.all()

@api.put("/posts/{post_id}", response=PostOut, auth=JWTAuth(), tags=["Posts"])
def update_post(request, post_id: int, data: PostCreate):
    from blog.models import Post
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.auth:
        return api.create_response(request, {"detail": "Not authorized"}, status=403)
    post.title = data.title
    post.content = data.content
    post.save()
    logger.info(f"Post updated: {post.id}")
    return post

@api.delete("/posts/{post_id}", auth=JWTAuth(), tags=["Posts"])
def delete_post(request, post_id: int):
    from blog.models import Post
    post = get_object_or_404(Post, id=post_id)
    if post.author != request.auth:
        return api.create_response(request, {"detail": "Not authorized"}, status=403)
    post.delete()
    logger.info(f"Post deleted: {post_id}")
    return {"success": True}

# --- ЭНДПОИНТЫ: КОММЕНТАРИИ (CRUD) ---
@api.post("/posts/{post_id}/comments", response=CommentOut, auth=JWTAuth(), tags=["Comments"])
def create_comment(request, post_id: int, data: CommentCreate):
    from blog.models import Post, Comment
    post = get_object_or_404(Post, id=post_id)
    comment = Comment.objects.create(post=post, author=request.auth, text=data.text)
    return comment

@api.put("/comments/{comment_id}", response=CommentOut, auth=JWTAuth(), tags=["Comments"])
def update_comment(request, comment_id: int, data: CommentCreate):
    from blog.models import Comment
    comment = get_object_or_404(Comment, id=comment_id)
    if comment.author != request.auth:
        return api.create_response(request, {"detail": "Not authorized"}, status=403)
    comment.text = data.text
    comment.save()
    return comment

@api.delete("/comments/{comment_id}", auth=JWTAuth(), tags=["Comments"])
def delete_comment(request, comment_id: int):
    from blog.models import Comment
    comment = get_object_or_404(Comment, id=comment_id)
    if comment.author != request.auth:
        return api.create_response(request, {"detail": "Not authorized"}, status=403)
    comment.delete()
    return {"success": True}
