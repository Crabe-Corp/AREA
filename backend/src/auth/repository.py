from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models.auth import EmailVerificationToken, OidcAccount, User, UserSession
from src.db.models.logs import ExecutionLog
from src.db.models.services import OAuthToken, Service
from src.db.models.workflows import Area
from src.db.session import get_db


class AuthRepository:
    """Database access layer for local authentication (MVP-07)."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        return await self._db.get(User, user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        result = await self._db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def create_user_with_verification_token(
        self,
        *,
        name: str,
        email: str,
        password_hash: str,
        locale: str,
        token_hash: str,
        token_expires_at: datetime,
    ) -> User:
        user = User(
            name=name,
            email=email,
            password_hash=password_hash,
            role="user",
            locale=locale,
            is_verified=False,
            is_active=True,
        )
        self._db.add(user)
        await self._db.flush()

        verification = EmailVerificationToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=token_expires_at,
        )
        self._db.add(verification)
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def get_verification_token(
        self,
        token_hash: str,
    ) -> EmailVerificationToken | None:
        result = await self._db.execute(
            select(EmailVerificationToken).where(EmailVerificationToken.token_hash == token_hash)
        )
        return result.scalar_one_or_none()

    async def mark_email_verified(
        self,
        *,
        user: User,
        token_record: EmailVerificationToken,
        verified_at: datetime,
    ) -> None:
        user.is_verified = True
        token_record.used_at = verified_at
        await self._db.commit()

    async def replace_verification_token(
        self,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
        invalidated_at: datetime,
    ) -> EmailVerificationToken:
        await self._db.execute(
            update(EmailVerificationToken)
            .where(
                EmailVerificationToken.user_id == user_id,
                EmailVerificationToken.used_at.is_(None),
            )
            .values(used_at=invalidated_at)
        )
        verification = EmailVerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self._db.add(verification)
        await self._db.commit()
        return verification

    async def create_session(
        self,
        *,
        user_id: UUID,
        refresh_token_hash: str,
        expires_at: datetime,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> UserSession:
        session = UserSession(
            user_id=user_id,
            refresh_token_hash=refresh_token_hash,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self._db.add(session)
        await self._db.commit()
        return session

    async def get_session_by_refresh_hash(
        self,
        refresh_token_hash: str,
    ) -> UserSession | None:
        result = await self._db.execute(select(UserSession).where(UserSession.refresh_token_hash == refresh_token_hash))
        return result.scalar_one_or_none()

    async def rotate_session(
        self,
        *,
        old_session: UserSession,
        revoked_at: datetime,
        new_refresh_token_hash: str,
        new_expires_at: datetime,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> UserSession:
        old_session.revoked_at = revoked_at
        new_session = UserSession(
            user_id=old_session.user_id,
            refresh_token_hash=new_refresh_token_hash,
            expires_at=new_expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self._db.add(new_session)
        await self._db.commit()
        return new_session

    async def revoke_session(
        self,
        *,
        session: UserSession,
        revoked_at: datetime,
    ) -> None:
        session.revoked_at = revoked_at
        await self._db.commit()

    async def update_password_hash(self, *, user: User, new_password_hash: str) -> None:
        user.password_hash = new_password_hash
        await self._db.commit()

    async def find_or_create_oidc_user(
        self,
        *,
        provider: str,
        provider_user_id: str,
        email: str,
        name: str,
        email_verified: bool,
    ) -> User:
        binding_res = await self._db.execute(
            select(OidcAccount).where(
                OidcAccount.provider == provider,
                OidcAccount.provider_user_id == provider_user_id,
            )
        )
        binding = binding_res.scalar_one_or_none()
        if binding is not None:
            user = await self.get_user_by_id(binding.user_id)
            if user is not None:
                return user

        user = await self.get_user_by_email(email)
        if user is None:
            user = User(
                name=name,
                email=email,
                password_hash=None,
                role="user",
                locale="fr",
                is_verified=email_verified,
                is_active=True,
            )
            self._db.add(user)
            await self._db.flush()
        elif email_verified and not user.is_verified:
            user.is_verified = True

        self._db.add(
            OidcAccount(
                user_id=user.id,
                provider=provider,
                provider_user_id=provider_user_id,
                email=email,
            )
        )
        await self._db.commit()
        await self._db.refresh(user)
        return user

    async def export_user_gdpr_data(self, *, user: User) -> dict[str, Any]:
        """Collect all personal data for `user` without exposing secrets or token hashes (SEC-GDPR)."""
        oidc_rows = list(
            (await self._db.execute(select(OidcAccount).where(OidcAccount.user_id == user.id))).scalars().all()
        )
        session_rows = list(
            (await self._db.execute(select(UserSession).where(UserSession.user_id == user.id))).scalars().all()
        )
        token_rows = list(
            (
                await self._db.execute(
                    select(OAuthToken, Service)
                    .join(Service, Service.id == OAuthToken.service_id)
                    .where(OAuthToken.user_id == user.id)
                )
            ).all()
        )
        area_rows = list((await self._db.execute(select(Area).where(Area.user_id == user.id))).scalars().all())
        area_ids = [area.id for area in area_rows]
        log_rows: list[ExecutionLog] = []
        if area_ids:
            log_rows = list(
                (await self._db.execute(select(ExecutionLog).where(ExecutionLog.area_id.in_(area_ids)))).scalars().all()
            )

        return {
            "schema": "solar.gdpr-portability.v1",
            "exported_at": datetime.now(UTC),
            "legal_basis": "GDPR Art. 15 (Right of access) & Art. 20 (Right to data portability)",
            "data_inventory": [
                {
                    "category": "Identity & Account Profile",
                    "table": "users",
                    "purpose": "Account authentication, localization, and workflow ownership",
                    "legal_basis": "Contract execution (Art. 6.1.b)",
                    "retention": "Until account deletion (DELETE /api/v1/auth/me)",
                    "excluded_secrets": ["password_hash"],
                },
                {
                    "category": "Linked OIDC Identities",
                    "table": "oidc_accounts",
                    "purpose": "Single sign-on (Google / GitHub) account linking",
                    "legal_basis": "Contract execution (Art. 6.1.b)",
                    "retention": "Until account deletion (cascade)",
                    "excluded_secrets": [],
                },
                {
                    "category": "Authentication Sessions",
                    "table": "user_sessions",
                    "purpose": "JWT refresh-token session management and security auditing",
                    "legal_basis": "Legitimate interest / Security (Art. 6.1.f)",
                    "retention": "7 days or until logout / account deletion",
                    "excluded_secrets": ["refresh_token_hash"],
                },
                {
                    "category": "Connected Service Authorizations",
                    "table": "oauth_tokens",
                    "purpose": "Execute user-configured Actions and REActions on third-party services",
                    "legal_basis": "Explicit user consent (Art. 6.1.a)",
                    "retention": "Until service disconnection or account deletion",
                    "excluded_secrets": [
                        "encrypted_access_token",
                        "encrypted_refresh_token",
                        "nonce_iv",
                    ],
                },
                {
                    "category": "Automation Workflows & Hooks",
                    "table": "areas / hooks",
                    "purpose": "Store and run user-defined automation pipelines",
                    "legal_basis": "Contract execution (Art. 6.1.b)",
                    "retention": "Until workflow or account deletion",
                    "excluded_secrets": ["webhook_secret_hash"],
                },
                {
                    "category": "Workflow Execution Logs",
                    "table": "execution_logs",
                    "purpose": "Provide execution trace and error diagnostics to the user",
                    "legal_basis": "Contract execution (Art. 6.1.b)",
                    "retention": "Until workflow or account deletion",
                    "excluded_secrets": [],
                },
            ],
            "profile": user,
            "oidc_accounts": [
                {
                    "provider": row.provider,
                    "email": row.email,
                    "created_at": row.created_at.isoformat(),
                }
                for row in oidc_rows
            ],
            "sessions": [
                {
                    "id": str(row.id),
                    "user_agent": row.user_agent,
                    "ip_address": row.ip_address,
                    "created_at": row.created_at.isoformat(),
                    "expires_at": row.expires_at.isoformat(),
                    "revoked_at": row.revoked_at.isoformat() if row.revoked_at else None,
                }
                for row in session_rows
            ],
            "service_connections": [
                {
                    "service": svc.name,
                    "display_name": svc.display_name,
                    "auth_type": svc.auth_type,
                    "connected": token.revoked_at is None,
                    "scopes": [s for s in (token.scopes or "").split() if s],
                    "expires_at": token.expires_at.isoformat() if token.expires_at else None,
                    "revoked_at": token.revoked_at.isoformat() if token.revoked_at else None,
                    "created_at": token.created_at.isoformat(),
                }
                for token, svc in token_rows
            ],
            "workflows": [
                {
                    "id": str(area.id),
                    "name": area.name,
                    "description": area.description,
                    "enabled": area.enabled,
                    "trigger": area.trigger,
                    "condition": area.condition,
                    "reactions": area.reactions,
                    "created_at": area.created_at.isoformat(),
                    "updated_at": area.updated_at.isoformat(),
                }
                for area in area_rows
            ],
            "execution_logs": [
                {
                    "id": log.id,
                    "area_id": str(log.area_id),
                    "status": log.status,
                    "steps_count": log.steps_count,
                    "trigger_payload": log.trigger_payload,
                    "step_results": log.step_results,
                    "error_message": log.error_message,
                    "duration_ms": log.duration_ms,
                    "executed_at": log.executed_at.isoformat(),
                }
                for log in log_rows
            ],
        }

    async def delete_user(self, *, user: User) -> None:
        """Permanently delete a user and cascade-remove all owned personal data (SEC-GDPR)."""
        await self._db.delete(user)
        await self._db.commit()

    async def rollback(self) -> None:
        await self._db.rollback()


def get_auth_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthRepository:
    """FastAPI dependency returning an AuthRepository bound to the current DB session."""
    return AuthRepository(db)
