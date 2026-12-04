from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import APIKeyCookie
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_token_user_id
from app.db.models import User
from app.db.session import get_session

session_cookie = APIKeyCookie(name=settings.auth_cookie_name, auto_error=False)
DatabaseSession = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    token: Annotated[str | None, Depends(session_cookie)],
    session: DatabaseSession,
) -> User:
    user_id: UUID | None = get_token_user_id(token) if token else None
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue",
        )
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue",
        )
    return user


async def require_browser_request(
    x_requested_with: Annotated[str | None, Header(alias="X-Requested-With")] = None,
) -> None:
    if x_requested_with != "TextAnalyzer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing browser request verification header",
        )


CurrentUser = Annotated[User, Depends(get_current_user)]
VerifiedBrowserRequest = Annotated[None, Depends(require_browser_request)]
