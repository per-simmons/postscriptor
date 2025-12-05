"""
Authentication Service - JWT tokens and password hashing for multi-tenant auth
"""
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional
from dataclasses import dataclass

import bcrypt
import jwt

from app.services.supabase import get_supabase_client


# JWT Configuration
JWT_SECRET = os.getenv("JWT_SECRET", secrets.token_hex(32))
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24 * 7  # 7 days


@dataclass
class Tenant:
    """Tenant data model"""
    id: str
    slug: str
    name: str
    username: str
    display_name: Optional[str] = None
    logo_url: Optional[str] = None
    primary_color: str = "#000000"
    features: dict = None
    airtable_api_key: Optional[str] = None
    airtable_base_id: Optional[str] = None
    airtable_stories_table: str = "Stories"
    ayrshare_profile_key: Optional[str] = None
    is_active: bool = True


class AuthService:
    """Handle authentication, JWT tokens, and tenant management"""

    def __init__(self):
        self.supabase = get_supabase_client()

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        """Verify a password against its hash"""
        return bcrypt.checkpw(
            password.encode('utf-8'),
            password_hash.encode('utf-8')
        )

    @staticmethod
    def create_token(tenant_id: str, tenant_slug: str) -> str:
        """Create a JWT token for authenticated tenant"""
        payload = {
            "tenant_id": tenant_id,
            "tenant_slug": tenant_slug,
            "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS),
            "iat": datetime.utcnow(),
        }
        return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

    @staticmethod
    def decode_token(token: str) -> Optional[dict]:
        """Decode and validate a JWT token"""
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    async def authenticate(self, username: str, password: str) -> Optional[tuple[str, Tenant]]:
        """
        Authenticate a user and return JWT token + tenant info
        Returns (token, tenant) on success, None on failure
        """
        try:
            # Look up tenant by username
            result = self.supabase.table("tenants").select("*").eq(
                "username", username
            ).eq("is_active", True).single().execute()

            if not result.data:
                return None

            tenant_data = result.data

            # Verify password
            if not self.verify_password(password, tenant_data["password_hash"]):
                return None

            # Create tenant object
            tenant = Tenant(
                id=tenant_data["id"],
                slug=tenant_data["slug"],
                name=tenant_data["name"],
                username=tenant_data["username"],
                display_name=tenant_data.get("display_name"),
                logo_url=tenant_data.get("logo_url"),
                primary_color=tenant_data.get("primary_color", "#000000"),
                features=tenant_data.get("features", {}),
                airtable_api_key=tenant_data.get("airtable_api_key"),
                airtable_base_id=tenant_data.get("airtable_base_id"),
                airtable_stories_table=tenant_data.get("airtable_stories_table", "Stories"),
                ayrshare_profile_key=tenant_data.get("ayrshare_profile_key"),
                is_active=tenant_data.get("is_active", True),
            )

            # Create JWT token
            token = self.create_token(tenant.id, tenant.slug)

            return token, tenant

        except Exception as e:
            print(f"Authentication error: {e}")
            return None

    async def get_tenant_by_id(self, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID"""
        try:
            result = self.supabase.table("tenants").select("*").eq(
                "id", tenant_id
            ).eq("is_active", True).single().execute()

            if not result.data:
                return None

            data = result.data
            return Tenant(
                id=data["id"],
                slug=data["slug"],
                name=data["name"],
                username=data["username"],
                display_name=data.get("display_name"),
                logo_url=data.get("logo_url"),
                primary_color=data.get("primary_color", "#000000"),
                features=data.get("features", {}),
                airtable_api_key=data.get("airtable_api_key"),
                airtable_base_id=data.get("airtable_base_id"),
                airtable_stories_table=data.get("airtable_stories_table", "Stories"),
                ayrshare_profile_key=data.get("ayrshare_profile_key"),
                is_active=data.get("is_active", True),
            )
        except Exception as e:
            print(f"Error fetching tenant: {e}")
            return None

    async def get_tenant_by_slug(self, slug: str) -> Optional[Tenant]:
        """Get tenant by slug"""
        try:
            result = self.supabase.table("tenants").select("*").eq(
                "slug", slug
            ).eq("is_active", True).single().execute()

            if not result.data:
                return None

            data = result.data
            return Tenant(
                id=data["id"],
                slug=data["slug"],
                name=data["name"],
                username=data["username"],
                display_name=data.get("display_name"),
                logo_url=data.get("logo_url"),
                primary_color=data.get("primary_color", "#000000"),
                features=data.get("features", {}),
                airtable_api_key=data.get("airtable_api_key"),
                airtable_base_id=data.get("airtable_base_id"),
                airtable_stories_table=data.get("airtable_stories_table", "Stories"),
                ayrshare_profile_key=data.get("ayrshare_profile_key"),
                is_active=data.get("is_active", True),
            )
        except Exception as e:
            print(f"Error fetching tenant by slug: {e}")
            return None

    async def create_tenant(
        self,
        slug: str,
        name: str,
        username: str,
        password: str,
        **kwargs
    ) -> Optional[Tenant]:
        """Create a new tenant"""
        try:
            password_hash = self.hash_password(password)

            data = {
                "slug": slug,
                "name": name,
                "username": username,
                "password_hash": password_hash,
                **kwargs
            }

            result = self.supabase.table("tenants").insert(data).execute()

            if result.data:
                return await self.get_tenant_by_id(result.data[0]["id"])
            return None

        except Exception as e:
            print(f"Error creating tenant: {e}")
            return None


# Singleton instance
_auth_service: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """Get singleton auth service instance"""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service
