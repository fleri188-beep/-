import os


BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-for-diploma-project")

    INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
    os.makedirs(INSTANCE_DIR, exist_ok=True)

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(INSTANCE_DIR, 'access_control.db')}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024

    UPLOAD_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"]
    PHOTOS_DIR = os.path.join(BASE_DIR, "app", "static", "photos")
    QR_CODES_DIR = os.path.join(BASE_DIR, "app", "static", "qr_codes")