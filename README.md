# BlogHub – Blog Management System

A beginner-friendly RESTful backend API built with **Python**, **FastAPI**, **SQLAlchemy 2.0**, **SQLite**, and **JWT Authentication**.

---

## Features

- **User Authentication**: Registration, login, bcrypt password hashing, and JWT Bearer tokens.
- **Role-Based Authorization**:
  - Standard `user` role: create posts and manage (update/delete) only their own posts.
  - `admin` role: manage all posts and view the registered users list.
- **Blog Post CRUD**: Create, read all, read single, update, and delete blog posts.
- **Search & Pagination**: Filter posts by keyword (`?search=fastapi`) and paginate (`?page=1&limit=10`).
- **Profile Picture Uploads**: Upload images (`POST /users/me/profile-picture`) saved to `uploads/` and served via `StaticFiles` at `/uploads/<filename>`.
- **Background Notifications**: Uses FastAPI `BackgroundTasks` to send welcome notifications on registration and post notifications on blog creation without blocking the API response.
- **Production Ready**: Health check (`GET /health`), CORS, timing/logging middleware, global error handlers, Docker Compose, GitHub Actions CI, and Render deployment config.

---

## Project Structure

```text
bloghub/
├── main.py                 # FastAPI app, middleware, CORS, exception handlers, StaticFiles
├── config.py               # Environment variable configuration (.env)
├── database.py             # SQLAlchemy 2.0 engine, Base, and get_db session dependency
├── requirements.txt        # Python dependencies
├── pytest.ini              # Pytest configuration
├── Dockerfile              # Container image definition
├── compose.yaml            # Docker Compose setup
├── render.yaml             # Render deployment blueprint
├── .env.example            # Template for environment variables
├── .gitignore
├── models/
│   ├── user.py             # User SQLAlchemy model
│   └── post.py             # Post SQLAlchemy model
├── schemas/
│   ├── user.py             # Pydantic models for auth & users
│   └── post.py             # Pydantic models for posts & pagination
├── routers/
│   ├── auth.py             # /auth/register, /auth/login
│   ├── users.py            # /users/me, /users/me/profile-picture, /users
│   └── posts.py            # /posts CRUD, /posts/me, search & pagination
├── services/
│   ├── auth_service.py     # Password hashing, JWT tokens, auth dependencies
│   ├── notification_service.py # FastAPI BackgroundTasks notifications
│   ├── user_service.py     # Registration, login check, image upload handling
│   └── post_service.py     # Blog CRUD, search, pagination, permission checks
├── tests/
│   ├── conftest.py         # Pytest fixtures (isolated SQLite DB, TestClient, tokens)
│   ├── test_auth.py        # Auth, role, health, and file upload tests
│   └── test_posts.py       # Blog CRUD, search, pagination, and permission tests
├── uploads/                # Uploaded profile images
└── .github/workflows/
    └── tests.yml           # GitHub Actions workflow running Pytest on push/PR
```

---

## Step-by-Step Local Setup

### 1. Navigate to the project folder
```bash
cd bloghub
```

### 2. Create and activate a virtual environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
Copy `.env.example` to `.env` (or edit `.env` directly):
```bash
cp .env.example .env
```
Update `SECRET_KEY` with a strong random value:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 5. Run the development server
```bash
uvicorn main:app --reload
```
Open your browser at:
- **Interactive Swagger UI**: http://127.0.0.1:8000/docs
- **Health Check**: http://127.0.0.1:8000/health

---

## Running Tests

Run the full Pytest suite (configured via `pytest.ini`):
```bash
python -m pytest
```
Every test runs against an isolated temporary SQLite database (`tmp_path`) created by fixtures in `tests/conftest.py`, keeping development data in `bloghub.db` completely separate.

---

## Running with Docker & Docker Compose

1. Make sure Docker Desktop / Docker Engine is running.
2. From inside `bloghub/`, start the container:
```bash
docker compose up --build
```
3. Visit http://localhost:8000/docs and http://localhost:8000/health.
4. To stop the container:
```bash
docker compose down
```

---

## API Endpoints Summary

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `GET` | `/health` | No | Health check (`{"status": "healthy"}`) |
| `POST` | `/auth/register` | No | Register a new user |
| `POST` | `/auth/login` | No | Login and get JWT access token |
| `GET` | `/users/me` | Yes | View logged-in user's profile |
| `POST` | `/users/me/profile-picture` | Yes | Upload profile picture (`multipart/form-data`) |
| `GET` | `/users` | Admin | List all registered users |
| `GET` | `/posts` | No | List published posts (`?search=&page=1&limit=10`) |
| `GET` | `/posts/me` | Yes | List current user's posts (including drafts) |
| `GET` | `/posts/{post_id}` | Optional | View a single blog post |
| `POST` | `/posts` | Yes | Create a new blog post |
| `PUT` | `/posts/{post_id}` | Owner / Admin | Update a blog post |
| `DELETE` | `/posts/{post_id}` | Owner / Admin | Delete a blog post |

> **Tip:** To authorize in Swagger UI (`/docs`), call `POST /auth/login`, copy the `access_token`, click **Authorize** at the top right, and paste the token.

---

## Deploying to Render

This project includes a ready-to-use `render.yaml` Blueprint file.

### Option A: Deploy via Render Blueprint (`render.yaml`)
1. Push the `bloghub/` directory as a repository to GitHub.
2. Sign in to [Render](https://render.com) and click **New + -> Blueprint**.
3. Connect your GitHub repository. Render automatically detects `render.yaml`.
4. Click **Apply** to deploy.

### Option B: Manual Web Service Setup on Render
1. Click **New + -> Web Service** and connect your GitHub repository.
2. Configure the service:
   - **Runtime**: `Python 3`
   - **Root Directory**: *(leave blank if `bloghub/` is the repo root, or set to `bloghub` if inside a parent folder)*
   - **Build Command**:
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     uvicorn main:app --host 0.0.0.0 --port $PORT
     ```
   - **Health Check Path**: `/health`
3. Add the following **Environment Variables** in the Render Dashboard:
   - `APP_NAME` = `BlogHub`
   - `DEBUG` = `False`
   - `SECRET_KEY` = *(click "Generate" or paste a 64-character hex string)*
   - `ALGORITHM` = `HS256`
   - `ACCESS_TOKEN_EXPIRE_MINUTES` = `60`
   - `DATABASE_URL` = `sqlite:///./bloghub.db` *(Note: Render's free tier filesystem resets on redeploy; attach a Render Disk or switch `DATABASE_URL` to a Render PostgreSQL URL for persistent production storage.)*
   - `CORS_ORIGINS` = `*` *(or your frontend domain, e.g. `https://myblog.onrender.com`)*
   - `UPLOAD_DIR` = `uploads`
4. Click **Create Web Service**. Once live, verify your deployment at:
   - `https://<your-app-name>.onrender.com/health` → returns `{"status": "healthy"}`
   - `https://<your-app-name>.onrender.com/docs` → opens the interactive Swagger UI
