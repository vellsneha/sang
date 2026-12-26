"""Who is calling. Set by the auth layer; readable by modules that may not import it."""

from fastapi import HTTPException, Request


def current(request: Request) -> dict:
    identity = getattr(request.state, "identity", None)
    if identity is None:
        raise HTTPException(401, "Please log in")
    return identity


def require_owner(request: Request) -> dict:
    identity = current(request)
    if identity["role"] != "owner":
        raise HTTPException(403, "Only the store owner can do this")
    return identity
