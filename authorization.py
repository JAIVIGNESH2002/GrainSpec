from fastapi import Depends, HTTPException

from auth import authenticate
import config


def authorize_tenant(
    identity: dict = Depends(authenticate)
):
    identity_key = (
        f"{identity['directory_id']}:"
        f"{identity['user_id']}"
    )

    tenant_id = config.TENANT_MEMBERSHIPS.get(
        identity_key
    )

    if tenant_id is None:
        raise HTTPException(
            status_code=403,
            detail="No authorized tenant membership"
        )

    return tenant_id