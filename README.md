# Travel Planner API

Невеликий REST API на **FastAPI** для керування проєктами подорожей та місцями.

---

## ️ Клонувати проєкт

```bash
git clone <repo_url>
cd travel-planner

```
##   Створити віртуальне середовище
```
python -m venv venv
source venv/bin/activate        # Mac / Linux
venv\Scripts\activate           # Windows
```
## Встановити залежності
```
pip install -r requirements.txt
```
## Авторизація
```
Username: admin
Password: 1234

```
## Запуск сервера
```
uvicorn main:app --reload
http://127.0.0.1:8000
```
## Документація (Swagger)
```
http://127.0.0.1:8000/docs#/

Натисни Authorize і введи логін і пароль:

Username: admin
Password: 1234
```
## Тест у Postman
```

Authorization → Basic Auth

Введи Username і Password:

Username: admin
Password: 1234
```