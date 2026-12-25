import os

os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/jobagent_test.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("UPLOAD_DIR", "/tmp/jobagent_test_uploads")
