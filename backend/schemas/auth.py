from pydantic import BaseModel, EmailStr, Field, SecretStr, field_validator


class _EmailRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().casefold()


class RegistrationRequest(_EmailRequest):
    password: SecretStr = Field(min_length=12, max_length=128)
    name: str | None = Field(default=None, max_length=255)


class LoginRequest(_EmailRequest):
    password: SecretStr = Field(min_length=1, max_length=128)
