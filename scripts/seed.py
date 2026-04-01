#!/usr/bin/env python3
"""Seed the database with initial users and articles."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.db.session import SessionLocal, engine
from app.db.session import Base
from app.models.user import User, UserRole
from app.models.article import Article
from app.core.security import hash_password

USERS = [
    {"username": "admin",  "email": "admin@example.com",  "password": "admin123",  "role": UserRole.admin},
    {"username": "editor", "email": "editor@example.com", "password": "editor123", "role": UserRole.editor},
    {"username": "user1",  "email": "user1@example.com",  "password": "user123",   "role": UserRole.user},
]

ARTICLES = [
    {"title": "Getting Started with FastAPI", "content": "FastAPI is a modern Python web framework built on top of Starlette and Pydantic.", "author_username": "admin"},
    {"title": "PostgreSQL Tips and Tricks",   "content": "PostgreSQL is a powerful open-source relational database with many advanced features.", "author_username": "editor"},
    {"title": "Python Best Practices",        "content": "Writing clean, maintainable Python code is essential for long-term project health.", "author_username": "user1"},
    {"title": "Docker for Developers",        "content": "Docker simplifies containerization and makes it easy to ship reproducible environments.", "author_username": "admin"},
    {"title": "JWT Authentication Explained", "content": "JSON Web Tokens are a compact, self-contained way to securely transmit information.", "author_username": "editor"},
]

def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Seed users
        created_users = {}
        for u in USERS:
            existing = db.query(User).filter(User.username == u["username"]).first()
            if not existing:
                user = User(
                    username=u["username"],
                    email=u["email"],
                    hashed_password=hash_password(u["password"]),
                    role=u["role"],
                )
                db.add(user)
                db.flush()
                created_users[u["username"]] = user
                print(f"  Created user: {u['username']} ({u['role']})")
            else:
                created_users[u["username"]] = existing
                print(f"  User already exists: {u['username']}")

        # Seed articles
        for a in ARTICLES:
            author = created_users.get(a["author_username"]) or db.query(User).filter(
                User.username == a["author_username"]
            ).first()
            if author:
                article = Article(title=a["title"], content=a["content"], author_id=author.id)
                db.add(article)
                print(f"  Created article: {a['title']}")

        db.commit()
        print("\nDatabase seeded successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("Seeding database...")
    seed()