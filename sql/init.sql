CREATE TYPE userrole AS ENUM ('user', 'editor', 'admin');

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    role userrole NOT NULL DEFAULT 'user',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS articles (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS ix_articles_title ON articles(title);
CREATE INDEX IF NOT EXISTS ix_users_username ON users(username);
CREATE INDEX IF NOT EXISTS ix_users_email ON users(email);

INSERT INTO users (username, email, hashed_password, role) VALUES
  ('admin',  'admin@example.com',  '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'admin'),
  ('editor', 'editor@example.com', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'editor'),
  ('user1',  'user1@example.com',  '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'user')
ON CONFLICT DO NOTHING;

INSERT INTO articles (title, content, author_id) VALUES
  ('Getting Started with FastAPI', 'FastAPI is a modern Python web framework...', 1),
  ('PostgreSQL Tips and Tricks',   'PostgreSQL is a powerful relational database...', 2),
  ('Python Best Practices',        'Writing clean Python code is essential...', 3),
  ('Docker for Developers',        'Docker simplifies containerization of applications...', 1),
  ('JWT Authentication Explained', 'JSON Web Tokens are a compact way to securely transmit info...', 2)
ON CONFLICT DO NOTHING;