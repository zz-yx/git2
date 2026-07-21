import random
import string
from datetime import datetime, timedelta, timezone

from jose import jwt
from redis import Redis
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.user import User
from app.redis_client import sms_code_key


class AuthError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def generate_sms_code(length: int) -> str:
    return "".join(random.choices(string.digits, k=length))


def send_login_code(redis_client: Redis, settings: Settings, phone: str) -> str:
    code = generate_sms_code(settings.sms_code_length)
    key = sms_code_key(phone)
    redis_client.setex(key, settings.sms_code_expire_seconds, code)
    # 本地开发：验证码写入 Redis，真实短信网关可在此对接
    return code


def verify_login_code(redis_client: Redis, phone: str, code: str) -> None:
    key = sms_code_key(phone)
    cached = redis_client.get(key)
    if cached is None:
        raise AuthError("验证码已过期或不存在", status_code=400)
    if cached != code:
        raise AuthError("验证码错误", status_code=400)
    redis_client.delete(key)


def get_or_create_user(db: Session, phone: str) -> User:
    user = db.query(User).filter(User.phone == phone).first()
    if user is None:
        user = User(phone=phone, is_active=True)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    if not user.is_active:
        raise AuthError("账号已被禁用", status_code=403)

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user


def create_access_token(settings: Settings, user: User) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {
        "sub": str(user.id),
        "phone": user.phone,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
