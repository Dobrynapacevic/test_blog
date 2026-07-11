import jwt
from django.test import TestCase
from django.contrib.auth.models import User
from django.conf import settings
from ninja.testing import TestClient
from blog.api import api
from blog.models import Post, Comment

class CleanBlogAPITestCase(TestCase):
    def setUp(self):
        self.client = TestClient(api)
        
        # Создаем двух тестовых пользователей
        self.user1 = User.objects.create_user(username="author_user", password="password123")
        self.user2 = User.objects.create_user(username="stranger_user", password="password123")
        
        # Генерируем валидный JWT-токен для первого пользователя (автора)
        self.token_user1 = jwt.encode({"user_id": self.user1.id}, settings.SECRET_KEY, algorithm="HS256")
        # ✅ ИСПРАВЛЕНО: Вместо "HTTP_AUTHORIZATION" используем чистый заголовок "Authorization"
        self.headers_user1 = {"Authorization": f"Bearer {self.token_user1}"}
        
        # Генерируем токен для второго пользователя (не автора)
        self.token_user2 = jwt.encode({"user_id": self.user2.id}, settings.SECRET_KEY, algorithm="HS256")
        self.headers_user2 = {"Authorization": f"Bearer {self.token_user2}"}
        
        # Базовый пост для проверки CRUD
        self.post = Post.objects.create(title="Test Post", content="Test Content", author=self.user1)

    # --- ТЕСТЫ АУТЕНТИФИКАЦИИ ---
    def test_register_user_success(self):
        """Успешная регистрация нового пользователя"""
        # ✅ ИСПРАВЛЕНО: Изменен URL с "/auth/register" на "/register"
        response = self.client.post("/register", json={"username": "new_user", "password": "password123"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username="new_user").exists())

    def test_register_duplicate_username_fails(self):
        """Ошибка регистрации, если имя пользователя уже занято"""
        # ✅ ИСПРАВЛЕНО: Изменен URL с "/auth/register" на "/register"
        response = self.client.post("/register", json={"username": "author_user", "password": "password123"})
        self.assertEqual(response.status_code, 400)

    def test_get_token_success(self):
        """Успешное получение JWT-токена при верных учетных данных"""
        response = self.client.post("/auth/token", json={"username": "author_user", "password": "password123"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.json())

    def test_get_token_invalid_credentials_fails(self):
        """Ошибка авторизации при неверном пароле"""
        response = self.client.post("/auth/token", json={"username": "author_user", "password": "wrong_password"})
        self.assertEqual(response.status_code, 401)

    # --- ТЕСТЫ СТАТЕЙ (POSTS CRUD) ---
    def test_create_post_success(self):
        """Успешное создание статьи авторизованным пользователем"""
        response = self.client.post(
            "/posts", 
            json={"title": "Hello World", "content": "My clean code content"}, 
            headers=self.headers_user1
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "Hello World")

    def test_create_post_unauthorized_fails(self):
        """Попытка создать статью без валидного JWT-токена завершается ошибкой 401"""
        response = self.client.post("/posts", json={"title": "Hack", "content": "Hack"})
        self.assertEqual(response.status_code, 401)

    def test_update_post_success(self):
        """Автор статьи может успешно отредактировать свой пост"""
        response = self.client.put(
            f"/posts/{self.post.id}", 
            json={"title": "Updated Title", "content": "Updated Content"}, 
            headers=self.headers_user1
        )
        self.assertEqual(response.status_code, 200)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Updated Title")

    def test_update_post_by_stranger_forbidden(self):
        """Пользователь не может редактировать чужие статьи (403 Forbidden)"""
        response = self.client.put(
            f"/posts/{self.post.id}", 
            json={"title": "Hacked Title", "content": "Hacked Content"}, 
            headers=self.headers_user2
        )
        self.assertEqual(response.status_code, 403)

    def test_delete_post_success(self):
        """Автор может успешно удалить свой пост"""
        response = self.client.delete(f"/posts/{self.post.id}", headers=self.headers_user1)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Post.objects.filter(id=self.post.id).exists())

    # --- ТЕСТЫ КОММЕНТАРИЕВ (COMMENTS CRUD) ---
    def test_create_comment_success(self):
        """Авторизованный пользователь может оставить комментарий к статье"""
        response = self.client.post(
            f"/posts/{self.post.id}/comments", 
            json={"text": "Awesome article!"}, 
            headers=self.headers_user2
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["text"], "Awesome article!")

    def test_update_comment_by_stranger_forbidden(self):
        """Попытка изменить чужой комментарий возвращает ошибку 403"""
        comment = Comment.objects.create(post=self.post, author=self.user1, text="Original Comment")
        response = self.client.put(
            f"/comments/{comment.id}", 
            json={"text": "Hacked Comment"}, 
            headers=self.headers_user2
        )
        self.assertEqual(response.status_code, 403)
