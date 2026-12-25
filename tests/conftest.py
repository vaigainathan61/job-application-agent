import os

os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/jobagent_test.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("UPLOAD_DIR", "/tmp/jobagent_test_uploads")
os.environ.setdefault("TAILORED_RESUMES_DIR", "/tmp/jobagent_test_tailored")
os.environ.setdefault("COVER_LETTERS_DIR", "/tmp/jobagent_test_cover_letters")
os.environ.setdefault("ARTIFACTS_DIR", "/tmp/jobagent_test_artifacts")
os.environ.setdefault("SCHEDULER_ENABLED", "false")
