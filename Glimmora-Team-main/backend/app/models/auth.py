import enum
import uuid
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import CITEXT, INET, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class UserStatus(str, enum.Enum):
    PENDING_ACTIVATION = "pending_activation"
    MFA_PENDING = "mfa_pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    LOCKED = "locked"


class AppRole(str, enum.Enum):
    CONTRIBUTOR = "contributor"
    ENTERPRISE = "enterprise"
    MENTOR = "mentor"
    ANALYTICS = "analytics"
    PLATFORM_ADMIN = "platform_admin"


class AuthProvider(str, enum.Enum):
    CREDENTIALS = "credentials"
    GOOGLE = "google"
    MICROSOFT = "microsoft"


class IdentityStatus(str, enum.Enum):
    ACTIVE = "active"
    REVOKED = "revoked"


class MembershipRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MANAGER = "manager"
    VIEWER = "viewer"


class MembershipStatus(str, enum.Enum):
    INVITED = "invited"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    REMOVED = "removed"


class InviteType(str, enum.Enum):
    ENTERPRISE_ADMIN = "enterprise_admin"
    REVIEWER = "reviewer"
    MENTOR = "mentor"
    ANALYTICS = "analytics"
    ENTERPRISE_MEMBER = "enterprise_member"


class FactorStatus(str, enum.Enum):
    PENDING_VERIFICATION = "pending_verification"
    ACTIVE = "active"
    REVOKED = "revoked"


class FactorType(str, enum.Enum):
    TOTP = "totp"


class ChallengePurpose(str, enum.Enum):
    LOGIN = "login"
    ACTIVATION = "activation"
    SENSITIVE_ACTION = "sensitive_action"


class VerificationChannel(str, enum.Enum):
    EMAIL = "email"
    SMS = "sms"


class VerificationPurpose(str, enum.Enum):
    REGISTER_EMAIL = "register_email"
    REGISTER_PHONE = "register_phone"
    PASSWORD_RESET = "password_reset"
    BILLING_ESIGN = "billing_esign"
    INVITE_ACTIVATION = "invite_activation"


class RegistrationType(str, enum.Enum):
    CONTRIBUTOR = "contributor"
    ENTERPRISE = "enterprise"
    REVIEWER = "reviewer"


class RegistrationStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    VERIFIED = "verified"
    APPROVED = "approved"
    REJECTED = "rejected"
    CONVERTED = "converted"


class OnboardingFlowType(str, enum.Enum):
    CONTRIBUTOR = "contributor"
    ENTERPRISE = "enterprise"


class OnboardingStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class OnboardingStepStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class ContributorTrack(str, enum.Enum):
    GENERAL = "general"
    STUDENT = "student"
    WOMEN = "women"


class ContributorType(str, enum.Enum):
    STUDENT = "student"
    WOMEN_WORKFORCE = "women_workforce"
    GENERAL_WORKFORCE = "general_workforce"


class DocumentType(str, enum.Enum):
    RESUME = "resume"
    INCORPORATION_CERTIFICATE = "incorporation_certificate"
    GOVERNMENT_ID = "government_id"
    NDA = "nda"
    SOW = "sow"


class ConsentTarget(str, enum.Enum):
    USER = "user"
    ORGANIZATION = "organization"


class ConsentType(str, enum.Enum):
    TERMS = "terms"
    PRIVACY = "privacy"
    CODE_OF_CONDUCT = "code_of_conduct"
    ANTI_HARASSMENT = "anti_harassment"
    FEE_ACK = "fee_ack"
    MARKETING = "marketing"
    ENTERPRISE_SERVICE_AGREEMENT = "enterprise_service_agreement"
    DATA_PROCESSING_AGREEMENT = "data_processing_agreement"
    NDA = "nda"


class OrganizationStatus(str, enum.Enum):
    PENDING_VERIFICATION = "pending_verification"
    ACTIVE = "active"
    SUSPENDED = "suspended"


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(CITEXT, unique=True, nullable=False)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[UserStatus] = mapped_column(Enum(UserStatus), nullable=False, default=UserStatus.PENDING_ACTIVATION)
    primary_role: Mapped[AppRole] = mapped_column(Enum(AppRole), nullable=False)
    first_name: Mapped[str | None] = mapped_column(String(100))
    last_name: Mapped[str | None] = mapped_column(String(100))
    display_name: Mapped[str | None] = mapped_column(String(200))
    phone_e164: Mapped[str | None] = mapped_column(String(32))
    phone_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    password_hash: Mapped[str | None] = mapped_column(Text)
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    session_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    mfa_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mfa_enrolled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_mfa_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    identities: Mapped[list["AuthIdentity"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    sessions: Mapped[list["UserSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    mfa_factors: Mapped[list["MFAFactor"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class AuthIdentity(TimestampMixin, Base):
    __tablename__ = "auth_identities"
    __table_args__ = (UniqueConstraint("provider", "provider_account_id", name="uq_auth_identity_provider_account"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[AuthProvider] = mapped_column(Enum(AuthProvider), nullable=False)
    provider_account_id: Mapped[str] = mapped_column(Text, nullable=False)
    provider_email: Mapped[str | None] = mapped_column(CITEXT)
    status: Mapped[IdentityStatus] = mapped_column(Enum(IdentityStatus), nullable=False, default=IdentityStatus.ACTIVE)
    access_token_encrypted: Mapped[str | None] = mapped_column(Text)
    refresh_token_encrypted: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="identities")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    session_version: Mapped[int] = mapped_column(Integer, nullable=False)
    mfa_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ip_address: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)
    remember_me: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="sessions")


class MFAFactor(Base):
    __tablename__ = "mfa_factors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    factor_type: Mapped[FactorType] = mapped_column(Enum(FactorType), nullable=False, default=FactorType.TOTP)
    authenticator_app: Mapped[str] = mapped_column(String(100), nullable=False, default="microsoft_authenticator")
    secret_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    otpauth_url_encrypted: Mapped[str | None] = mapped_column(Text)
    issuer: Mapped[str] = mapped_column(String(200), nullable=False, default="GlimmoraTeam")
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[FactorStatus] = mapped_column(Enum(FactorStatus), nullable=False, default=FactorStatus.PENDING_VERIFICATION)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["User"] = relationship(back_populates="mfa_factors")
    recovery_codes: Mapped[list["MFARecoveryCode"]] = relationship(back_populates="factor", cascade="all, delete-orphan")


class MFARecoveryCode(Base):
    __tablename__ = "mfa_recovery_codes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mfa_factor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("mfa_factors.id", ondelete="CASCADE"), nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    factor: Mapped["MFAFactor"] = relationship(back_populates="recovery_codes")


class MFAChallenge(Base):
    __tablename__ = "mfa_challenges"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_token_hash: Mapped[str] = mapped_column(Text, nullable=False)
    purpose: Mapped[ChallengePurpose] = mapped_column(Enum(ChallengePurpose), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ip_address: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class VerificationChallenge(Base):
    __tablename__ = "verification_challenges"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    channel: Mapped[VerificationChannel] = mapped_column(Enum(VerificationChannel), nullable=False)
    purpose: Mapped[VerificationPurpose] = mapped_column(Enum(VerificationPurpose), nullable=False)
    destination: Mapped[str] = mapped_column(Text, nullable=False)
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Organization(TimestampMixin, Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    org_type: Mapped[str | None] = mapped_column(String(100))
    industry: Mapped[str | None] = mapped_column(String(150))
    company_size: Mapped[str | None] = mapped_column(String(50))
    website: Mapped[str | None] = mapped_column(Text)
    hq_country: Mapped[str | None] = mapped_column(String(100))
    hq_city: Mapped[str | None] = mapped_column(String(100))
    incorporation_country: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[OrganizationStatus] = mapped_column(Enum(OrganizationStatus), nullable=False, default=OrganizationStatus.PENDING_VERIFICATION)
    created_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))


class OrganizationMembership(TimestampMixin, Base):
    __tablename__ = "organization_memberships"
    __table_args__ = (UniqueConstraint("organization_id", "user_id", name="uq_org_membership_org_user"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[MembershipRole] = mapped_column(Enum(MembershipRole), nullable=False)
    status: Mapped[MembershipStatus] = mapped_column(Enum(MembershipStatus), nullable=False, default=MembershipStatus.INVITED)
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invited_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))


class UserInvitation(Base):
    __tablename__ = "user_invitations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    email: Mapped[str] = mapped_column(CITEXT, nullable=False)
    invite_type: Mapped[InviteType] = mapped_column(Enum(InviteType), nullable=False)
    intended_role: Mapped[AppRole] = mapped_column(Enum(AppRole), nullable=False)
    membership_role: Mapped[MembershipRole | None] = mapped_column(Enum(MembershipRole))
    token_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invited_by_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class RegistrationApplication(TimestampMixin, Base):
    __tablename__ = "registration_applications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    registration_type: Mapped[RegistrationType] = mapped_column(Enum(RegistrationType), nullable=False)
    status: Mapped[RegistrationStatus] = mapped_column(Enum(RegistrationStatus), nullable=False, default=RegistrationStatus.DRAFT)
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_provider: Mapped[AuthProvider | None] = mapped_column(Enum(AuthProvider))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    converted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    step_data: Mapped[list["RegistrationApplicationData"]] = relationship(back_populates="application", cascade="all, delete-orphan")


class RegistrationApplicationData(Base):
    __tablename__ = "registration_application_data"
    __table_args__ = (UniqueConstraint("application_id", "step_key", name="uq_registration_application_step_key"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    application_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("registration_applications.id", ondelete="CASCADE"), nullable=False)
    step_key: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    application: Mapped["RegistrationApplication"] = relationship(back_populates="step_data")


class ContributorProfile(TimestampMixin, Base):
    __tablename__ = "contributor_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    contributor_type: Mapped[ContributorType] = mapped_column(Enum(ContributorType), nullable=False)
    track: Mapped[ContributorTrack | None] = mapped_column(Enum(ContributorTrack))
    country: Mapped[str | None] = mapped_column(String(100))
    dob: Mapped[date | None] = mapped_column(Date)
    timezone: Mapped[str | None] = mapped_column(String(100))
    department_category: Mapped[str | None] = mapped_column(String(100))
    department_other: Mapped[str | None] = mapped_column(String(150))
    weekly_availability_hours: Mapped[int | None] = mapped_column(Integer)
    degree: Mapped[str | None] = mapped_column(String(150))
    branch: Mapped[str | None] = mapped_column(String(150))
    linkedin_url: Mapped[str | None] = mapped_column(Text)
    career_stage: Mapped[str | None] = mapped_column(String(100))
    years_experience: Mapped[str | None] = mapped_column(String(20))
    mentor_acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    skills: Mapped[list["ContributorSkill"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class ContributorSkill(Base):
    __tablename__ = "contributor_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_name", "skill_bucket", name="uq_contributor_skill_bucket"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("contributor_profiles.user_id", ondelete="CASCADE"), nullable=False)
    skill_name: Mapped[str] = mapped_column(String(150), nullable=False)
    skill_bucket: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    user: Mapped["ContributorProfile"] = relationship(back_populates="skills")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="SET NULL"))
    document_type: Mapped[DocumentType] = mapped_column(Enum(DocumentType), nullable=False)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    file_name: Mapped[str] = mapped_column(Text, nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(255))
    file_size: Mapped[int | None] = mapped_column(BigInteger)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Consent(Base):
    __tablename__ = "consents"
    __table_args__ = (
        CheckConstraint(
            "(target_type = 'USER' and user_id is not null and organization_id is null) or "
            "(target_type = 'ORGANIZATION' and organization_id is not null)",
            name="consent_target_presence",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    target_type: Mapped[ConsentTarget] = mapped_column(Enum(ConsentTarget), nullable=False)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    consent_type: Mapped[ConsentType] = mapped_column(Enum(ConsentType), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    ip_address: Mapped[str | None] = mapped_column(INET)
    user_agent: Mapped[str | None] = mapped_column(Text)


class OnboardingRun(Base):
    __tablename__ = "onboarding_runs"
    __table_args__ = (
        CheckConstraint(
            "(flow_type = 'CONTRIBUTOR' and user_id is not null) or "
            "(flow_type = 'ENTERPRISE' and organization_id is not null)",
            name="onboarding_flow_target_presence",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    flow_type: Mapped[OnboardingFlowType] = mapped_column(Enum(OnboardingFlowType), nullable=False)
    status: Mapped[OnboardingStatus] = mapped_column(Enum(OnboardingStatus), nullable=False, default=OnboardingStatus.NOT_STARTED)
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    steps: Mapped[list["OnboardingStepState"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class OnboardingStepState(Base):
    __tablename__ = "onboarding_step_state"
    __table_args__ = (UniqueConstraint("onboarding_run_id", "step_key", name="uq_onboarding_run_step_key"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    onboarding_run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("onboarding_runs.id", ondelete="CASCADE"), nullable=False)
    step_key: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[OnboardingStepStatus] = mapped_column(Enum(OnboardingStepStatus), nullable=False, default=OnboardingStepStatus.NOT_STARTED)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    last_saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    run: Mapped["OnboardingRun"] = relationship(back_populates="steps")


Index("idx_users_status", User.status)
Index("idx_users_role", User.primary_role)
Index("idx_auth_identities_user_id", AuthIdentity.user_id)
Index("idx_auth_identities_provider_email", AuthIdentity.provider_email)
Index("idx_user_sessions_user_id", UserSession.user_id)
Index("idx_user_sessions_expires_at", UserSession.expires_at)
Index("idx_mfa_recovery_codes_factor_id", MFARecoveryCode.mfa_factor_id)
Index("idx_mfa_challenges_user_id", MFAChallenge.user_id)
Index("idx_mfa_challenges_expires_at", MFAChallenge.expires_at)
Index("idx_verification_challenges_user_id", VerificationChallenge.user_id)
Index("idx_verification_challenges_destination", VerificationChallenge.destination)
Index("idx_user_invitations_email", UserInvitation.email)
Index("idx_documents_owner_user_id", Document.owner_user_id)
Index("idx_documents_organization_id", Document.organization_id)
Index("idx_consents_user_id", Consent.user_id)
Index("idx_consents_organization_id", Consent.organization_id)
