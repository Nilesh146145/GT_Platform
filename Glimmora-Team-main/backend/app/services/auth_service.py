import base64
import io
from datetime import UTC, datetime, timedelta

import qrcode
from sqlalchemy.orm import Session

from app.core.security import (
    build_totp_uri,
    create_access_token,
    create_refresh_token,
    decrypt_value,
    encrypt_value,
    generate_recovery_codes,
    generate_token_value,
    generate_totp_secret,
    get_password_hash,
    hash_token,
    normalize_email,
    verify_password,
    verify_totp,
)
from app.models.auth import (
    AppRole,
    AuthIdentity,
    AuthProvider,
    ChallengePurpose,
    ContributorProfile,
    ContributorType,
    MFAChallenge,
    MFAFactor,
    MFARecoveryCode,
    Organization,
    RegistrationApplication,
    RegistrationStatus,
    RegistrationType,
    User,
    UserSession,
    UserStatus,
    VerificationChallenge,
    VerificationChannel,
    VerificationPurpose,
)
from app.schemas.auth import (
    ContributorRegistrationRequest,
    EnterpriseRegistrationRequest,
    PasswordLoginRequest,
)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _build_qr_data_url(otpauth_url: str) -> str:
        image = qrcode.make(otpauth_url)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"

    def ensure_mfa_factor(self, user: User) -> MFAFactor:
        factor = (
            self.db.query(MFAFactor)
            .filter(
                MFAFactor.user_id == user.id,
                MFAFactor.revoked_at.is_(None),
            )
            .order_by(MFAFactor.created_at.desc())
            .first()
        )
        if factor:
            return factor

        secret = generate_totp_secret()
        factor = MFAFactor(
            user_id=user.id,
            secret_encrypted=encrypt_value(secret),
            otpauth_url_encrypted=encrypt_value(build_totp_uri(secret, user.email)),
            label=user.email,
        )
        self.db.add(factor)
        self.db.commit()
        self.db.refresh(factor)
        return factor

    def register_contributor(self, payload: ContributorRegistrationRequest) -> tuple[User, str]:
        email = normalize_email(payload.email)
        existing_user = self.db.query(User).filter(User.email == email, User.deleted_at.is_(None)).one_or_none()
        if existing_user:
            raise ValueError("An account with this email already exists")
        user = User(
            email=email,
            status=UserStatus.MFA_PENDING,
            primary_role=AppRole.CONTRIBUTOR,
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            display_name=f"{payload.first_name.strip()} {payload.last_name.strip()}",
            password_hash=get_password_hash(payload.password),
            mfa_required=True,
        )
        self.db.add(user)
        self.db.flush()

        self.db.add(
            AuthIdentity(
                user_id=user.id,
                provider=AuthProvider.CREDENTIALS,
                provider_account_id=email,
                provider_email=email,
            )
        )
        self.db.add(
            ContributorProfile(
                user_id=user.id,
                contributor_type=ContributorType(payload.contributor_type),
                country=payload.country,
            )
        )
        self.db.add(
            RegistrationApplication(
                user_id=user.id,
                registration_type=RegistrationType.CONTRIBUTOR,
                status=RegistrationStatus.CONVERTED,
                current_step=4,
                source_provider=AuthProvider.CREDENTIALS,
                converted_at=datetime.now(UTC),
            )
        )

        secret = generate_totp_secret()
        factor = MFAFactor(
            user_id=user.id,
            secret_encrypted=encrypt_value(secret),
            otpauth_url_encrypted=encrypt_value(build_totp_uri(secret, email)),
            label=email,
        )
        self.db.add(factor)
        self.db.commit()
        otpauth_url = build_totp_uri(secret, email)
        return user, otpauth_url

    def register_enterprise(self, payload: EnterpriseRegistrationRequest) -> tuple[User, Organization, str]:
        email = normalize_email(payload.email)
        existing_user = self.db.query(User).filter(User.email == email, User.deleted_at.is_(None)).one_or_none()
        if existing_user:
            raise ValueError("An account with this email already exists")
        user = User(
            email=email,
            status=UserStatus.MFA_PENDING,
            primary_role=AppRole.ENTERPRISE,
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            display_name=f"{payload.first_name.strip()} {payload.last_name.strip()}",
            password_hash=get_password_hash(payload.password),
            mfa_required=True,
        )
        self.db.add(user)
        self.db.flush()

        organization = Organization(
            name=payload.organization_name.strip(),
            org_type=payload.organization_type,
            incorporation_country=payload.incorporation_country,
            created_by_user_id=user.id,
        )
        self.db.add(organization)
        self.db.add(
            AuthIdentity(
                user_id=user.id,
                provider=AuthProvider.CREDENTIALS,
                provider_account_id=email,
                provider_email=email,
            )
        )
        self.db.add(
            RegistrationApplication(
                user_id=user.id,
                registration_type=RegistrationType.ENTERPRISE,
                status=RegistrationStatus.CONVERTED,
                current_step=4,
                source_provider=AuthProvider.CREDENTIALS,
                converted_at=datetime.now(UTC),
            )
        )

        secret = generate_totp_secret()
        factor = MFAFactor(
            user_id=user.id,
            secret_encrypted=encrypt_value(secret),
            otpauth_url_encrypted=encrypt_value(build_totp_uri(secret, email)),
            label=email,
        )
        self.db.add(factor)
        self.db.commit()
        otpauth_url = build_totp_uri(secret, email)
        return user, organization, otpauth_url

    def build_mfa_setup_payload(self, user_id: str, otpauth_url: str) -> dict[str, str]:
        return {
            "user_id": user_id,
            "next_step": "mfa_setup",
            "otpauth_url": otpauth_url,
            "qr_code_data_url": self._build_qr_data_url(otpauth_url),
        }

    def get_mfa_setup_payload(self, user: User) -> dict[str, str]:
        factor = self.ensure_mfa_factor(user)
        secret = decrypt_value(factor.secret_encrypted)
        otpauth_url = (
            decrypt_value(factor.otpauth_url_encrypted)
            if factor.otpauth_url_encrypted
            else build_totp_uri(secret, user.email)
        )
        payload = self.build_mfa_setup_payload(str(user.id), otpauth_url)
        payload["manual_secret"] = secret
        payload["issuer"] = factor.issuer
        payload["label"] = factor.label
        return payload

    def password_login(self, payload: PasswordLoginRequest) -> User:
        email = normalize_email(payload.email)
        user = self.db.query(User).filter(User.email == email, User.deleted_at.is_(None)).one_or_none()
        if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
            raise ValueError("Invalid email or password")
        return user

    def create_mfa_challenge(self, user: User, remember_me: bool) -> MFAChallenge:
        raw_session_token = generate_token_value()
        challenge = MFAChallenge(
            user_id=user.id,
            session_token_hash=hash_token(raw_session_token),
            purpose=ChallengePurpose.LOGIN,
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
        self.db.add(challenge)
        self.db.commit()
        self.db.refresh(challenge)
        return challenge

    def complete_mfa_challenge(self, challenge: MFAChallenge, code: str) -> dict[str, str]:
        factor = (
            self.db.query(MFAFactor)
            .filter(
                MFAFactor.user_id == challenge.user_id,
                MFAFactor.revoked_at.is_(None),
                MFAFactor.verified_at.is_not(None),
            )
            .order_by(MFAFactor.created_at.desc())
            .first()
        )
        if not factor:
            raise ValueError("No active MFA factor found")

        secret = decrypt_value(factor.secret_encrypted)
        if not verify_totp(secret, code):
            challenge.attempt_count += 1
            self.db.commit()
            raise ValueError("Invalid MFA code")

        user = self.db.query(User).filter(User.id == challenge.user_id).one()
        challenge.verified_at = datetime.now(UTC)
        challenge.consumed_at = datetime.now(UTC)
        user.last_mfa_at = datetime.now(UTC)
        user.last_login_at = datetime.now(UTC)

        session_token = generate_token_value()
        session = UserSession(
            user_id=user.id,
            session_token_hash=hash_token(session_token),
            session_version=user.session_version,
            mfa_verified=True,
            expires_at=datetime.now(UTC) + timedelta(days=30),
            remember_me=True,
        )
        self.db.add(session)
        self.db.commit()

        access_token = create_access_token(str(user.id), {"role": user.primary_role.value, "mfa_verified": True})
        refresh_token = create_refresh_token(str(user.id), str(session.id))
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "session_token": session_token,
            "user_id": str(user.id),
        }

    def complete_mfa_setup(self, user: User, code: str) -> dict[str, str]:
        factor = (
            self.db.query(MFAFactor)
            .filter(MFAFactor.user_id == user.id, MFAFactor.revoked_at.is_(None))
            .order_by(MFAFactor.created_at.desc())
            .first()
        )
        if not factor:
            raise ValueError("MFA factor not found")

        secret = decrypt_value(factor.secret_encrypted)
        if not verify_totp(secret, code):
            raise ValueError("Invalid MFA code")

        factor.verified_at = datetime.now(UTC)
        user.mfa_enabled = True
        user.mfa_enrolled_at = datetime.now(UTC)
        user.status = UserStatus.ACTIVE

        recovery_codes = generate_recovery_codes()
        for recovery_code in recovery_codes:
            self.db.add(MFARecoveryCode(mfa_factor_id=factor.id, code_hash=hash_token(recovery_code)))

        session_token = generate_token_value()
        session = UserSession(
            user_id=user.id,
            session_token_hash=hash_token(session_token),
            session_version=user.session_version,
            mfa_verified=True,
            expires_at=datetime.now(UTC) + timedelta(days=30),
            remember_me=True,
        )
        self.db.add(session)
        self.db.commit()

        access_token = create_access_token(str(user.id), {"role": user.primary_role.value, "mfa_verified": True})
        refresh_token = create_refresh_token(str(user.id), str(session.id))
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "session_token": session_token,
            "user_id": str(user.id),
        }

    def logout(self, session_token: str) -> dict[str, str]:
        session = (
            self.db.query(UserSession)
            .filter(UserSession.session_token_hash == hash_token(session_token))
            .one_or_none()
        )
        if not session:
            raise ValueError("Session not found")

        session.revoked_at = datetime.now(UTC)
        self.db.commit()
        return {"status": "logged_out"}

    def reset_password_with_verified_otp(self, email: str, code: str, new_password: str) -> dict[str, str]:
        normalized_email = normalize_email(email)
        user = self.db.query(User).filter(User.email == normalized_email, User.deleted_at.is_(None)).one_or_none()
        if not user:
            raise ValueError("Account not found")

        challenge = (
            self.db.query(VerificationChallenge)
            .filter(
                VerificationChallenge.destination == normalized_email,
                VerificationChallenge.channel == VerificationChannel.EMAIL,
                VerificationChallenge.purpose == VerificationPurpose.PASSWORD_RESET,
                VerificationChallenge.consumed_at.is_(None),
            )
            .order_by(VerificationChallenge.created_at.desc())
            .first()
        )
        if not challenge:
            raise ValueError("Password reset OTP not found")

        if challenge.expires_at < datetime.now(UTC):
            raise ValueError("OTP code expired")

        if challenge.code_hash != hash_token(code):
            challenge.attempt_count += 1
            self.db.commit()
            raise ValueError("Invalid OTP code")

        user.password_hash = get_password_hash(new_password)
        user.password_changed_at = datetime.now(UTC)
        user.session_version += 1
        challenge.verified_at = challenge.verified_at or datetime.now(UTC)
        challenge.consumed_at = datetime.now(UTC)

        active_sessions = (
            self.db.query(UserSession)
            .filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
            .all()
        )
        for session in active_sessions:
            session.revoked_at = datetime.now(UTC)

        self.db.commit()
        return {"status": "password_reset"}
