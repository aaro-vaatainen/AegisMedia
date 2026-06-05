from __future__ import annotations

import os

from fastapi import Depends, Header, HTTPException, status

from aegismedia.api.dependencies import Runtime, get_runtime


async def require_api_key(
    x_aegismedia_api_key: str | None = Header(default=None),
    runtime: Runtime = Depends(get_runtime),
) -> None:
    if not runtime.config.project.api.require_api_key:
        return
    expected = os.getenv("AEGISMEDIA_API_KEY", "dev-secret")
    if x_aegismedia_api_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid AegisMedia API key.",
        )
