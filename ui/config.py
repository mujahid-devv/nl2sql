import os

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8080")
AUDIT_LOG_PATH = os.getenv(
    "AUDIT_LOG_PATH",
    os.path.join(os.path.dirname(__file__), "..", "app", "audit", "audit.log"),
)
