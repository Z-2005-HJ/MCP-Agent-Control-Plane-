import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(subject: str, session_id: str, role: str, tenant_id: str) -> tuple[str, str, datetime]:
    expires_at = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    jti = hashlib.sha256(f"{session_id}:{uuid.uuid4()}".encode("utf-8")).hexdigest()
    payload = {
        "sub": subject,
        "sid": session_id,
        "jti": jti,
        "role": role,
        "tenant_id": tenant_id,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm="HS256")
    return token, jti, expires_at


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.secret_key.get_secret_value(), algorithms=["HS256"])
    except JWTError as exc:
        raise ValueError("Invalid access token") from exc


def generate_api_key() -> tuple[str, str, str]:
    raw = f"mcp_{secrets.token_urlsafe(32)}"
    hashed = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return raw, hashed, raw[:12]

