from datetime import UTC, datetime

from authlib.integrations.starlette_client import OAuth
from fastapi import Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.auth import AppRole, AuthIdentity, AuthProvider, User, UserStatus
from app.services.auth_service import AuthService


settings = get_settings()
oauth = OAuth()

if settings.google_client_id and settings.google_client_secret:
    oauth.register(
        name="google",
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        client_kwargs={"scope": "openid email profile"},
    )

if settings.microsoft_client_id and settings.microsoft_client_secret:
    oauth.register(
        name="microsoft",
        server_metadata_url=(
            f"https://login.microsoftonline.com/{settings.microsoft_tenant_id}"
            "/v2.0/.well-known/openid-configuration"
        ),
        client_id=settings.microsoft_client_id,
        client_secret=settings.microsoft_client_secret,
        client_kwargs={"scope": "openid email profile offline_access"},
    )


class OAuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.auth_service = AuthService(db)

    @staticmethod
    def _requested_role(role: str | None) -> AppRole:
        return AppRole.ENTERPRISE if role == "enterprise" else AppRole.CONTRIBUTOR

    async def start_google_login(self, request: Request, role: str | None = None):
        client = oauth.create_client("google")
        if client is None:
            raise ValueError("Google OAuth is not configured")
        if role is not None:
            request.session["oauth_role"] = role
        elif "oauth_role" not in request.session:
            request.session["oauth_role"] = "contributor"
        return await client.authorize_redirect(
            request,
            str(settings.google_redirect_uri),
            prompt="select_account consent",
        )

    async def finish_google_login(self, request: Request) -> dict[str, str]:
        client = oauth.create_client("google")
        if client is None:
            raise ValueError("Google OAuth is not configured")

        token = await client.authorize_access_token(request)
        user_info = token.get("userinfo")
        if not user_info:
            user_info = await client.userinfo(token=token)

        return self._finalize_oauth_login(
            provider=AuthProvider.GOOGLE,
            provider_account_id=str(user_info["sub"]),
            email=str(user_info["email"]).strip().lower(),
            name=str(user_info.get("name") or user_info["email"]),
            first_name=str(user_info.get("given_name") or ""),
            last_name=str(user_info.get("family_name") or ""),
            requested_role=self._requested_role(request.session.pop("oauth_role", None)),
        )

    async def start_microsoft_login(self, request: Request, role: str | None = None):
        client = oauth.create_client("microsoft")
        if client is None:
            raise ValueError("Microsoft OAuth is not configured")
        if role is not None:
            request.session["oauth_role"] = role
        elif "oauth_role" not in request.session:
            request.session["oauth_role"] = "contributor"
        return await client.authorize_redirect(
            request,
            str(settings.microsoft_redirect_uri),
            prompt="select_account",
        )

    async def finish_microsoft_login(self, request: Request) -> dict[str, str]:
        client = oauth.create_client("microsoft")
        if client is None:
            raise ValueError("Microsoft OAuth is not configured")

        # Microsoft multi-tenant auth via "common" returns a tenant-specific issuer
        # in the ID token, so we skip the metadata issuer equality check here and
        # rely on signature, nonce, audience, and access-token-backed userinfo.
        token = await client.authorize_access_token(request, claims_options={})
        user_info = token.get("userinfo")
        if not user_info:
            user_info = await client.userinfo(token=token)

        email = str(
            user_info.get("email")
            or user_info.get("preferred_username")
            or user_info.get("upn")
            or ""
        ).strip().lower()
        if not email:
            raise ValueError("Microsoft account email was not provided")

        provider_account_id = str(user_info.get("sub") or user_info.get("oid") or email)
        display_name = str(user_info.get("name") or email)
        first_name = str(user_info.get("given_name") or "")
        last_name = str(user_info.get("family_name") or "")

        return self._finalize_oauth_login(
            provider=AuthProvider.MICROSOFT,
            provider_account_id=provider_account_id,
            email=email,
            name=display_name,
            first_name=first_name,
            last_name=last_name,
            requested_role=self._requested_role(request.session.pop("oauth_role", None)),
        )

    def _finalize_oauth_login(
        self,
        *,
        provider: AuthProvider,
        provider_account_id: str,
        email: str,
        name: str,
        first_name: str,
        last_name: str,
        requested_role: AppRole,
    ) -> dict[str, str]:
        identity = (
            self.db.query(AuthIdentity)
            .filter(
                AuthIdentity.provider == provider,
                AuthIdentity.provider_account_id == provider_account_id,
            )
            .one_or_none()
        )

        if identity:
            user = self.db.query(User).filter(User.id == identity.user_id).one()
        else:
            user = self.db.query(User).filter(User.email == email, User.deleted_at.is_(None)).one_or_none()
            if not user:
                user = User(
                    email=email,
                    status=UserStatus.MFA_PENDING,
                    primary_role=requested_role,
                    display_name=name,
                    first_name=first_name,
                    last_name=last_name,
                    mfa_required=True,
                )
                self.db.add(user)
                self.db.flush()

            self.db.add(
                AuthIdentity(
                    user_id=user.id,
                    provider=provider,
                    provider_account_id=provider_account_id,
                    provider_email=email,
                    last_used_at=datetime.now(UTC),
                )
            )
            self.db.commit()

        if not user.mfa_enabled:
            payload = self.auth_service.get_mfa_setup_payload(user)
            payload["role"] = user.primary_role.value
            payload["next_step"] = "mfa_setup"
            return payload

        challenge = self.auth_service.create_mfa_challenge(user, remember_me=True)
        return {
            "user_id": str(user.id),
            "role": user.primary_role.value,
            "challenge_id": str(challenge.id),
            "next_step": "mfa_verify",
        }
