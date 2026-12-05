from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


def _strip_required(value: str, field_label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_label} cannot be empty")
    return cleaned


class DoctorRegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: EmailStr = Field(max_length=255)
    phone: str = Field(min_length=7, max_length=20)
    medical_registration_number: str = Field(min_length=3, max_length=100)
    specialization: str = Field(min_length=2, max_length=150)
    hospital_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=72)
    confirm_password: str = Field(min_length=8, max_length=72)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _strip_required(value, "Full name")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned = _strip_required(value, "Phone number")
        allowed_characters = set("0123456789+-() ")
        if not all(ch in allowed_characters for ch in cleaned):
            raise ValueError("Phone number contains invalid characters")
        digits = "".join(ch for ch in cleaned if ch.isdigit())
        if not 7 <= len(digits) <= 15:
            raise ValueError("Phone number must contain 7 to 15 digits")
        return cleaned

    @field_validator("medical_registration_number")
    @classmethod
    def validate_reg_number(cls, value: str) -> str:
        return _strip_required(value, "Medical registration number")

    @field_validator("specialization")
    @classmethod
    def validate_specialization(cls, value: str) -> str:
        return _strip_required(value, "Specialization")

    @field_validator("hospital_name")
    @classmethod
    def validate_hospital_name(cls, value: str) -> str:
        return _strip_required(value, "Hospital / clinic name")

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password cannot exceed 72 UTF-8 bytes")
        return value

    @model_validator(mode="after")
    def validate_passwords_match(self) -> "DoctorRegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Password and confirm password do not match")
        return self


class DoctorRegisterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    phone: str | None = None
    medical_registration_number: str | None = None
    specialization: str | None = None
    hospital_name: str | None = None
    role: str
    is_active: bool
    status: str
    message: str
