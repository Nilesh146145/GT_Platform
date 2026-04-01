from datetime import UTC, datetime, timedelta
import uuid

from sqlalchemy.orm import Session
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

from app.core.config import get_settings
from app.core.security import generate_numeric_code, hash_token
from app.models.auth import VerificationChallenge, VerificationChannel, VerificationPurpose
from app.services.email_service import EmailService


settings = get_settings()


class OTPService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.email_service = EmailService()

    @staticmethod
    def _channel_value(channel: str) -> VerificationChannel:
        return VerificationChannel(channel)

    @staticmethod
    def _purpose_value(purpose: str) -> VerificationPurpose:
        return VerificationPurpose(purpose)

    @staticmethod
    def _normalize_destination(destination: str, channel: str) -> str:
        cleaned = destination.strip()
        if channel == VerificationChannel.SMS.value:
            return cleaned.replace(" ", "").replace("-", "")
        return cleaned.lower()

    def _get_client(self) -> Client:
        if not settings.twilio_account_sid or not settings.twilio_auth_token or not settings.twilio_verify_service_sid:
            raise ValueError("Twilio Verify is not configured")
        return Client(settings.twilio_account_sid, settings.twilio_auth_token)

    def send_otp(
        self,
        *,
        destination: str,
        channel: str,
        purpose: str,
        user_id: str | None = None,
    ) -> dict[str, str]:
        destination = self._normalize_destination(destination, channel)
        if channel == VerificationChannel.EMAIL.value:
            return self._send_email_otp(
                destination=destination,
                purpose=purpose,
                user_id=user_id,
            )

        client = self._get_client()
        try:
            verification = client.verify.v2.services(settings.twilio_verify_service_sid).verifications.create(
                to=destination,
                channel=channel,
            )
        except TwilioRestException as exc:
            raise ValueError(str(exc.msg or "Failed to send OTP")) from exc

        challenge = VerificationChallenge(
            user_id=uuid.UUID(user_id) if user_id else None,
            channel=self._channel_value(channel),
            purpose=self._purpose_value(purpose),
            destination=destination,
            code_hash=hash_token(verification.sid),
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
        self.db.add(challenge)
        self.db.commit()

        return {
            "status": str(verification.status),
            "destination": destination,
            "channel": channel,
            "purpose": purpose,
            "next_step": "otp_verify",
        }

    def verify_otp(
        self,
        *,
        destination: str,
        channel: str,
        purpose: str,
        code: str,
    ) -> dict[str, str]:
        destination = self._normalize_destination(destination, channel)
        if channel == VerificationChannel.EMAIL.value:
            return self._verify_email_otp(
                destination=destination,
                purpose=purpose,
                code=code,
            )

        client = self._get_client()
        try:
            verification_check = client.verify.v2.services(
                settings.twilio_verify_service_sid
            ).verification_checks.create(
                to=destination,
                code=code,
            )
        except TwilioRestException as exc:
            raise ValueError(str(exc.msg or "Failed to verify OTP")) from exc

        challenge = (
            self.db.query(VerificationChallenge)
            .filter(
                VerificationChallenge.destination == destination,
                VerificationChallenge.channel == self._channel_value(channel),
                VerificationChallenge.purpose == self._purpose_value(purpose),
                VerificationChallenge.consumed_at.is_(None),
            )
            .order_by(VerificationChallenge.created_at.desc())
            .first()
        )
        if not challenge and channel == VerificationChannel.SMS.value:
            challenge = (
                self.db.query(VerificationChallenge)
                .filter(
                    VerificationChallenge.channel == VerificationChannel.SMS,
                    VerificationChallenge.purpose == self._purpose_value(purpose),
                    VerificationChallenge.consumed_at.is_(None),
                )
                .order_by(VerificationChallenge.created_at.desc())
                .first()
            )
        if not challenge:
            raise ValueError("OTP challenge not found")

        if verification_check.status != "approved":
            challenge.attempt_count += 1
            self.db.commit()
            raise ValueError("Invalid OTP code")

        challenge.verified_at = datetime.now(UTC)
        challenge.consumed_at = datetime.now(UTC)
        self.db.commit()

        return {
            "status": "approved",
            "destination": destination,
            "channel": channel,
            "purpose": purpose,
            "next_step": "verified",
        }

    def _send_email_otp(
        self,
        *,
        destination: str,
        purpose: str,
        user_id: str | None = None,
    ) -> dict[str, str]:
        code = generate_numeric_code(6)
        self.email_service.send_otp_email(
            to_email=destination,
            code=code,
            purpose=purpose,
        )

        challenge = VerificationChallenge(
            user_id=uuid.UUID(user_id) if user_id else None,
            channel=VerificationChannel.EMAIL,
            purpose=self._purpose_value(purpose),
            destination=destination,
            code_hash=hash_token(code),
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
        self.db.add(challenge)
        self.db.commit()

        return {
            "status": "pending",
            "destination": destination,
            "channel": VerificationChannel.EMAIL.value,
            "purpose": purpose,
            "next_step": "otp_verify",
        }

    def _verify_email_otp(
        self,
        *,
        destination: str,
        purpose: str,
        code: str,
    ) -> dict[str, str]:
        challenge = (
            self.db.query(VerificationChallenge)
            .filter(
                VerificationChallenge.destination == destination,
                VerificationChallenge.channel == VerificationChannel.EMAIL,
                VerificationChallenge.purpose == self._purpose_value(purpose),
                VerificationChallenge.consumed_at.is_(None),
            )
            .order_by(VerificationChallenge.created_at.desc())
            .first()
        )
        if not challenge:
            raise ValueError("OTP challenge not found")

        if challenge.expires_at < datetime.now(UTC):
            raise ValueError("OTP code expired")

        if challenge.code_hash != hash_token(code):
            challenge.attempt_count += 1
            self.db.commit()
            raise ValueError("Invalid OTP code")

        challenge.verified_at = datetime.now(UTC)
        if challenge.purpose != VerificationPurpose.PASSWORD_RESET:
            challenge.consumed_at = datetime.now(UTC)
        self.db.commit()

        return {
            "status": "approved",
            "destination": destination,
            "channel": VerificationChannel.EMAIL.value,
            "purpose": purpose,
            "next_step": "verified",
        }
