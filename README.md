# Articles API

A REST API for managing users and articles, built with FastAPI, PostgreSQL, and JWT authentication.

## Stack

- Python 3.12, FastAPI, SQLAlchemy 2.0
- PostgreSQL 16
- JWT auth with bcrypt password hashing
- pytest with 94% test coverage

## Getting Started

Copy the example env file and start the services:

```bash
cp .env.example .env
docker-compose up --build
```

Once running:
- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Loading Initial Data

The database is initialized automatically via `sql/init.sql` on first run. To seed it with sample users and articles, run:

```bash
docker-compose exec app python scripts/seed.py
```

Default accounts after seeding:

- `admin` / `admin123` — full access
- `editor` / `editor123` — can view and update any article
- `user1` / `user123` — can manage their own articles

## Running Tests

```bash
docker-compose exec app pytest tests/ -v
```

## Permissions

Users can create and manage their own articles. Editors can view and update any article. Admins have full access to all articles and users.

## Project Structure

```
app/
├── api/v1/endpoints/   # route handlers
├── core/               # config, JWT security
├── db/                 # database session
├── models/             # SQLAlchemy models
└── schemas/            # Pydantic schemas
scripts/
└── seed.py             # database seeder
sql/
└── init.sql            # initial schema and data
tests/
└── test_api.py         # endpoint tests
```
