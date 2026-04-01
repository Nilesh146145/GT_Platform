from pydantic import BaseModel, EmailStr, Field


class ContributorRegistrationRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    first_name: str
    last_name: str
    contributor_type: str
    country: str


class EnterpriseRegistrationRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    first_name: str
    last_name: str
    organization_name: str
    organization_type: str
    incorporation_country: str


class PasswordLoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember_me: bool = False


class MFASetupStartRequest(BaseModel):
    user_id: str


class MFASetupVerifyRequest(BaseModel):
    user_id: str
    code: str = Field(min_length=6, max_length=6)


class MFAChallengeVerifyRequest(BaseModel):
    challenge_id: str
    code: str = Field(min_length=6, max_length=6)


class OTPSendRequest(BaseModel):
    destination: str
    channel: str = Field(pattern="^(sms|email)$")
    purpose: str = Field(
        pattern="^(register_email|register_phone|password_reset|billing_esign|invite_activation)$"
    )
    user_id: str | None = None


class OTPVerifyRequest(BaseModel):
    destination: str
    channel: str = Field(pattern="^(sms|email)$")
    purpose: str = Field(
        pattern="^(register_email|register_phone|password_reset|billing_esign|invite_activation)$"
    )
    code: str = Field(min_length=4, max_length=10)


class PasswordResetConfirmRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)
    password: str = Field(min_length=8)


class LogoutRequest(BaseModel):
    session_token: str = Field(min_length=10)
