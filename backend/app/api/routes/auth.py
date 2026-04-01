import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.auth import User
from app.schemas.auth import (
    ContributorRegistrationRequest,
    EnterpriseRegistrationRequest,
    LogoutRequest,
    MFAChallengeVerifyRequest,
    MFASetupVerifyRequest,
    OTPVerifyRequest,
    OTPSendRequest,
    PasswordResetConfirmRequest,
    PasswordLoginRequest,
)
from app.services.auth_service import AuthService
from app.services.oauth_service import OAuthService
from app.services.otp_service import OTPService

router = APIRouter()
settings = get_settings()


@router.get("/health")
def auth_health() -> dict[str, str]:
    return {"status": "auth-router-ready"}


@router.post("/register/contributor")
def register_contributor(
    payload: ContributorRegistrationRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    try:
        user, otpauth_url = service.register_contributor(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return service.build_mfa_setup_payload(str(user.id), otpauth_url)


@router.post("/register/enterprise")
def register_enterprise(
    payload: EnterpriseRegistrationRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    try:
        user, organization, otpauth_url = service.register_enterprise(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    response = service.build_mfa_setup_payload(str(user.id), otpauth_url)
    response["organization_id"] = str(organization.id)
    return response


@router.post("/login/password")
def login_password(
    payload: PasswordLoginRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    try:
        user = service.password_login(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    if not user.mfa_enabled:
        return {
            "user_id": str(user.id),
            "role": user.primary_role.value,
            "next_step": "mfa_setup",
        }

    challenge = service.create_mfa_challenge(user, payload.remember_me)
    return {
        "user_id": str(user.id),
        "role": user.primary_role.value,
        "challenge_id": str(challenge.id),
        "next_step": "mfa_verify",
    }


@router.post("/mfa/setup/verify")
def verify_mfa_setup(
    payload: MFASetupVerifyRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    user = db.query(User).filter(User.id == uuid.UUID(payload.user_id)).one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    service = AuthService(db)
    try:
        return service.complete_mfa_setup(user, payload.code)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/mfa/setup/{user_id}")
def get_mfa_setup(
    user_id: str,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    user = db.query(User).filter(User.id == uuid.UUID(user_id)).one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    service = AuthService(db)
    try:
        return service.get_mfa_setup_payload(user)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/mfa/challenge/verify")
def verify_mfa_challenge(
    payload: MFAChallengeVerifyRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    from app.models.auth import MFAChallenge

    challenge = db.query(MFAChallenge).filter(MFAChallenge.id == uuid.UUID(payload.challenge_id)).one_or_none()
    if not challenge:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challenge not found")

    service = AuthService(db)
    try:
        return service.complete_mfa_challenge(challenge, payload.code)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/logout")
def logout(
    payload: LogoutRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    try:
        return service.logout(payload.session_token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/password/reset")
def password_reset(
    payload: PasswordResetConfirmRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    try:
        return service.reset_password_with_verified_otp(payload.email, payload.code, payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/otp/send")
def send_otp(
    payload: OTPSendRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = OTPService(db)
    try:
        return service.send_otp(
            destination=payload.destination,
            channel=payload.channel,
            purpose=payload.purpose,
            user_id=payload.user_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/otp/verify")
def verify_otp(
    payload: OTPVerifyRequest,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = OTPService(db)
    try:
        return service.verify_otp(
            destination=payload.destination,
            channel=payload.channel,
            purpose=payload.purpose,
            code=payload.code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/oauth/google/start")
async def oauth_google_start(
    request: Request,
    role: str | None = None,
    db: Session = Depends(get_db),
):
    service = OAuthService(db)
    try:
        return await service.start_google_login(request, role=role)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/oauth/google/callback")
async def oauth_google_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    service = OAuthService(db)
    try:
        result = await service.finish_google_login(request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    frontend_base = str(settings.frontend_url).rstrip("/")
    if result["next_step"] == "mfa_setup":
        return RedirectResponse(
            url=(
                f"{frontend_base}/auth/mfa-setup"
                f"?userId={result['user_id']}"
                f"&role={result['role']}"
            ),
            status_code=status.HTTP_302_FOUND,
        )

    if result["next_step"] == "mfa_verify":
        return RedirectResponse(
            url=(
                f"{frontend_base}/auth/login"
                f"?oauth=google"
                f"&challengeId={result['challenge_id']}"
                f"&userId={result['user_id']}"
                f"&role={result['role']}"
            ),
            status_code=status.HTTP_302_FOUND,
        )

    return RedirectResponse(url=f"{frontend_base}/auth/login", status_code=status.HTTP_302_FOUND)


@router.get("/oauth/microsoft/start")
async def oauth_microsoft_start(
    request: Request,
    role: str | None = None,
    retry: str | None = None,
    db: Session = Depends(get_db),
):
    if retry == "1":
        request.session["microsoft_retry"] = "1"
    service = OAuthService(db)
    try:
        return await service.start_microsoft_login(request, role=role)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/oauth/microsoft/callback")
async def oauth_microsoft_callback(
    request: Request,
    db: Session = Depends(get_db),
):
    frontend_base = str(settings.frontend_url).rstrip("/")
    oauth_error = request.query_params.get("error")
    oauth_error_description = request.query_params.get("error_description", "")
    if oauth_error:
        already_retried = request.session.pop("microsoft_retry", None) == "1"
        if "AADSTS650051" in oauth_error_description and not already_retried:
            return RedirectResponse(
                url=f"{settings.api_v1_prefix}/auth/oauth/microsoft/start?retry=1",
                status_code=status.HTTP_302_FOUND,
            )
        return RedirectResponse(
            url=(
                f"{frontend_base}/auth/login"
                f"?error=OAuthCallbackError"
            ),
            status_code=status.HTTP_302_FOUND,
        )

    service = OAuthService(db)
    try:
        result = await service.finish_microsoft_login(request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if result["next_step"] == "mfa_setup":
        return RedirectResponse(
            url=(
                f"{frontend_base}/auth/mfa-setup"
                f"?userId={result['user_id']}"
                f"&role={result['role']}"
            ),
            status_code=status.HTTP_302_FOUND,
        )

    if result["next_step"] == "mfa_verify":
        return RedirectResponse(
            url=(
                f"{frontend_base}/auth/login"
                f"?oauth=microsoft"
                f"&challengeId={result['challenge_id']}"
                f"&userId={result['user_id']}"
                f"&role={result['role']}"
            ),
            status_code=status.HTTP_302_FOUND,
        )

    return RedirectResponse(url=f"{frontend_base}/auth/login", status_code=status.HTTP_302_FOUND)
