from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.entities import Quota, Role, Tenant, TenantUser

settings = get_settings()


async def ensure_default_admin(session: AsyncSession) -> None:
    tenant = await session.scalar(select(Tenant).where(Tenant.slug == "platform"))
    if tenant is None:
        tenant = Tenant(name="Platform Tenant", slug="platform")
        session.add(tenant)
        await session.flush()
        session.add(Quota(tenant_id=tenant.id))

    admin = await session.scalar(select(TenantUser).where(TenantUser.email == settings.default_admin_email))
    if admin is None:
        session.add(
            TenantUser(
                tenant_id=tenant.id,
                email=settings.default_admin_email,
                full_name="Platform Admin",
                password_hash=hash_password(settings.default_admin_password.get_secret_value()),
                role=Role.admin,
            )
        )
    await session.commit()
