# Django + React Auth Template

A production-ready, full-stack authentication template built with Django REST Framework and React (Vite + TypeScript). Clone it, configure it, and start building features immediately.


## Demo

https://github.com/user-attachments/assets/41bf52d7-1598-4a22-a4f1-1fddcc79ef2b


![Python](https://img.shields.io/badge/Python-3.12+-blue)
![Django](https://img.shields.io/badge/Django-6.0-green)
![React](https://img.shields.io/badge/React-18-61dafb)
![Tests](https://img.shields.io/badge/Tests-111%20passing-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## What's included

- Email-only authentication
- UUID primary keys
- Email verification
- Password reset
- Auto-login after email verification
- Session invalidation on password reset
- Session-based auth with CSRF protection
- Rate limiting on all sensitive endpoints
- Attempt limits and resend cooldowns on all code flows
- Stale unverified account cleanup on re-registration
- Delete account with password confirmation
- Django admin configured for the custom user model
- 111 automated tests

---

## Stack

| Layer     | Technology                          |
|-----------|-------------------------------------|
| Backend   | Django 6, Django REST Framework     |
| Database  | PostgreSQL                          |
| Cache     | Local memory (dev) / Redis (prod)   |
| Frontend  | React 18, TypeScript, Vite          |
| UI        | React Bootstrap                     |
| HTTP      | Axios (session cookies + CSRF)      |

---

## Project structure

```
├── backend/
│   ├── apps/
│   │   └── users/
│   │       ├── admin.py
│   │       ├── emails.py
│   │       ├── models.py
│   │       ├── serializers.py
│   │       ├── tests.py
│   │       ├── urls.py
│   │       └── views.py
│   ├── config/
│   │   ├── settings.py
│   │   └── urls.py
│   ├── .env.example
│   ├── manage.py
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── api/
    │   │   └── auth.ts
    │   ├── components/
    │   │   ├── Navbar.tsx
    │   │   ├── PasswordInput.tsx
    │   │   ├── ProtectedRoute.tsx
    │   │   └── PublicRoute.tsx
    │   ├── contexts/
    │   │   └── AuthContext.tsx
    │   ├── hooks/
    │   │   └── usePageTitle.ts
    │   ├── pages/
    │   │   ├── ForgotPassword.tsx
    │   │   ├── Home.tsx
    │   │   ├── Login.tsx
    │   │   ├── Profile.tsx
    │   │   └── Register.tsx
    │   ├── styles/
    │   │   └── page-container.css
    │   ├── types/
    │   │   └── index.ts
    │   ├── utils/
    │   │   └── errors.ts
    │   ├── App.tsx
    │   ├── config.ts
    │   ├── index.css
    │   └── main.tsx
    ├── index.html
    └── vite.config.ts
```

---

## Quick start

### 1. Clone

```bash
git clone https://github.com/VladimirStojanovski/Django-react-starter-kit
cd Django-react-starter-kit
```

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env - set SECRET_KEY, DB_*, and email settings at minimum
```

```bash
createdb your_db_name           # or use pgAdmin / psql
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api/*` to `http://127.0.0.1:8000` - see `vite.config.ts`.

---

## Customising for a new project

### Branding - one file

Edit `frontend/src/config.ts`:

```ts
export const APP_CONFIG = {
  name: "YourApp",
  brandPrefix: "Your",    // rendered in accent colour in the navbar
  tagline: "Your tagline here.",
  description: "A short description of what you are building.",
};
```

The navbar, home page, and browser tab title all update automatically.

### Accent colour - one line

Edit `frontend/src/index.css`. Change only this line:

```css
--color-accent-rgb: 200, 255, 0;
```

Every derived value - input focus rings, button glow, navbar indicator, card highlight - updates automatically. Format is `R, G, B`.

> If switching to a dark accent like violet, also set `--color-accent-text: #ffffff` so the primary button label stays readable.

### Email copy

Edit `backend/apps/users/emails.py`. The two functions `send_verification_email` and `send_password_reset_email` contain all email subject lines and body text.

### Adding fields to the user model

The `CustomUser` model in `models.py` is a standard `AbstractBaseUser`. Add fields there, create a migration, and expose them via `UserSerializer` in `serializers.py`.

---

## Environment variables

| Variable                    | Required | Default                              | Description                          |
|-----------------------------|----------|--------------------------------------|--------------------------------------|
| `SECRET_KEY`                | ✅       | -                                    | Django secret key                    |
| `DEBUG`                     |          | `False`                              | Enable debug mode                    |
| `ALLOWED_HOSTS`             |          | `localhost,127.0.0.1`                | Comma-separated allowed hosts        |
| `DB_NAME`                   | ✅       | -                                    | PostgreSQL database name             |
| `DB_USER`                   | ✅       | -                                    | PostgreSQL user                      |
| `DB_PASSWORD`               | ✅       | -                                    | PostgreSQL password                  |
| `DB_HOST`                   |          | `localhost`                          | PostgreSQL host                      |
| `DB_PORT`                   |          | `5432`                               | PostgreSQL port                      |
| `CORS_ALLOWED_ORIGINS`      |          | `http://localhost:5173`              | Comma-separated CORS origins         |
| `CSRF_TRUSTED_ORIGINS`      |          | `http://localhost:5173,...`          | Comma-separated CSRF origins         |
| `EMAIL_BACKEND`             |          | `console.EmailBackend`               | Django email backend                 |
| `EMAIL_HOST`                |          | -                                    | SMTP host                            |
| `EMAIL_HOST_USER`           |          | -                                    | SMTP user                            |
| `EMAIL_HOST_PASSWORD`       |          | -                                    | SMTP password                        |
| `DEFAULT_FROM_EMAIL`        |          | `noreply@yourdomain.com`             | From address for all emails          |
| `SESSION_COOKIE_SECURE`     |          | `False`                              | Set `True` in production (HTTPS)     |
| `CSRF_COOKIE_SECURE`        |          | `False`                              | Set `True` in production (HTTPS)     |
| `CACHE_BACKEND`             |          | `locmem.LocMemCache`                 | Set to `django_redis` in production  |
| `REDIS_URL`                 |          | -                                    | Required when using Redis cache      |

Full reference: see `.env.example`.

---

## Running tests

```bash
cd backend
python manage.py test apps.users
```

---

## Production checklist

- [ ] `DEBUG=False`
- [ ] Strong `SECRET_KEY` (50+ random chars)
- [ ] `SESSION_COOKIE_SECURE=True`
- [ ] `CSRF_COOKIE_SECURE=True`
- [ ] `SECURE_SSL_REDIRECT=True`
- [ ] `SECURE_HSTS_SECONDS=31536000`
- [ ] Real SMTP credentials in `EMAIL_*` variables
- [ ] Redis cache (`CACHE_BACKEND=django_redis.cache.RedisCache`)
- [ ] `ALLOWED_HOSTS` set to your domain
- [ ] `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` set to your domain
- [ ] Weekly cron job for `python manage.py clearsessions`
- [ ] Production WSGI/ASGI server (gunicorn, uvicorn)

---

## License

MIT
