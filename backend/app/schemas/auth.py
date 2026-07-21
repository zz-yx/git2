import re

from pydantic import BaseModel, Field, field_validator

PHONE_PATTERN = re.compile(r"^1[3-9]\d{9}$")


class SendCodeRequest(BaseModel):
    phone: str = Field(..., description="中国大陆手机号")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        phone = value.strip()
        if not PHONE_PATTERN.fullmatch(phone):
            raise ValueError("手机号格式不正确")
        return phone


class SendCodeResponse(BaseModel):
    message: str = "验证码已发送"
    expire_seconds: int
    debug_code: str | None = None


class LoginRequest(BaseModel):
    phone: str = Field(..., description="中国大陆手机号")
    code: str = Field(..., min_length=4, max_length=8, description="短信验证码")

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        phone = value.strip()
        if not PHONE_PATTERN.fullmatch(phone):
            raise ValueError("手机号格式不正确")
        return phone

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        code = value.strip()
        if not code.isdigit():
            raise ValueError("验证码必须为数字")
        return code


class UserOut(BaseModel):
    id: int
    phone: str
    is_active: bool

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
