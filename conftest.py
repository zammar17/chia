import os

# Override DATABASE_URL before any app module is imported
os.environ["DATABASE_URL"] = "sqlite:///./test.db"