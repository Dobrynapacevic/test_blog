# Бэкенд для Блога (Django Ninja)

### Запуск через Docker
1. Соберите и запустите контейнеры:
   ```bash
   docker-compose up --build
   ```
2. Создайте суперпользователя для админки:
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

### Спецификация API
После запуска интерактивная документация (Swagger) доступна по адресу:
* **http://127.0.0**

### Запуск тестов
```bash
docker-compose exec web python manage.py test

```
