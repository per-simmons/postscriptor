"""
Authentication API Routes - Login, logout, and session management
"""
from fastapi import APIRouter, HTTPException, Depends, Response, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional

from app.services.auth import get_auth_service, AuthService, Tenant


router = APIRouter()
security = HTTPBearer(auto_error=False)


# Request/Response Models
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    success: bool
    token: str
    tenant: dict


class TenantResponse(BaseModel):
    id: str
    slug: str
    name: str
    username: str
    display_name: Optional[str]
    logo_url: Optional[str]
    primary_color: str
    features: dict


def tenant_to_dict(tenant: Tenant) -> dict:
    """Convert Tenant dataclass to dict for response"""
    return {
        "id": tenant.id,
        "slug": tenant.slug,
        "name": tenant.name,
        "username": tenant.username,
        "display_name": tenant.display_name,
        "logo_url": tenant.logo_url,
        "primary_color": tenant.primary_color,
        "features": tenant.features or {},
    }


async def get_current_tenant(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service),
) -> Optional[Tenant]:
    """Dependency to get current authenticated tenant from JWT token"""
    if not credentials:
        return None

    token = credentials.credentials
    payload = auth_service.decode_token(token)

    if not payload:
        return None

    tenant_id = payload.get("tenant_id")
    if not tenant_id:
        return None

    return await auth_service.get_tenant_by_id(tenant_id)


async def require_auth(
    tenant: Optional[Tenant] = Depends(get_current_tenant),
) -> Tenant:
    """Dependency that requires authentication - raises 401 if not authenticated"""
    if not tenant:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return tenant


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    """
    Authenticate with username and password.
    Returns JWT token and tenant info on success.
    """
    result = await auth_service.authenticate(request.username, request.password)

    if not result:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    token, tenant = result

    return LoginResponse(
        success=True,
        token=token,
        tenant=tenant_to_dict(tenant),
    )


@router.post("/logout")
async def logout():
    """
    Logout endpoint.
    Since we use stateless JWT, this is primarily for client-side cleanup.
    """
    return {"success": True, "message": "Logged out successfully"}


@router.get("/me")
async def get_current_user(
    tenant: Tenant = Depends(require_auth),
):
    """
    Get current authenticated tenant info.
    Requires valid JWT token in Authorization header.
    """
    return {
        "authenticated": True,
        "tenant": tenant_to_dict(tenant),
    }


@router.get("/verify")
async def verify_token(
    tenant: Optional[Tenant] = Depends(get_current_tenant),
):
    """
    Verify if current token is valid.
    Returns authentication status without requiring auth.
    """
    if tenant:
        return {
            "valid": True,
            "tenant_slug": tenant.slug,
        }
    return {
        "valid": False,
        "tenant_slug": None,
    }
