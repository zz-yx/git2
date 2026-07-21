from fastapi import APIRouter, Depends, HTTPException
from redis import Redis
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.redis_client import get_redis
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    SendCodeRequest,
    SendCodeResponse,
    UserOut,
)
from app.services.auth import (
    AuthError,
    create_access_token,
    get_or_create_user,
    send_login_code,
    verify_login_code,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/send-code", response_model=SendCodeResponse)
def send_code(
    payload: SendCodeRequest,
    redis_client: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> SendCodeResponse:
    try:
        code = send_login_code(redis_client, settings, payload.phone)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"Redis 不可用: {exc}") from exc

    return SendCodeResponse(
        expire_seconds=settings.sms_code_expire_seconds,
        debug_code=code if settings.sms_code_debug_return else None,
    )


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    redis_client: Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> LoginResponse:
    try:
        verify_login_code(redis_client, payload.phone, payload.code)
        user = get_or_create_user(db, payload.phone)
        token = create_access_token(settings, user)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"服务不可用: {exc}") from exc

    return LoginResponse(
        access_token=token,
        user=UserOut.model_validate(user),
    )
