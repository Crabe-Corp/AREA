from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models.auth import EmailVerificationToken, OidcAccount, User, UserSession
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

    async def rollback(self) -> None:
        await self._db.rollback()


def get_auth_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthRepository:
    """FastAPI dependency returning an AuthRepository bound to the current DB session."""
    return AuthRepository(db)
