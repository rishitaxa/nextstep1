"""Authentication tests."""
from __future__ = annotations

import pytest
from httpx import AsyncClient


class TestAuth:
    @pytest.mark.asyncio
    async def test_register(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "newuser@example.com", "password": "TestPass123!"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["email_verified"] is False
        assert "access_token" in response.cookies
        assert "refresh_token" in response.cookies

    @pytest.mark.asyncio
    async def test_register_duplicate(self, client: AsyncClient):
        # First registration
        await client.post(
            "/api/v1/auth/register",
            json={"email": "dup@example.com", "password": "TestPass123!"},
        )
        # Second registration
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "dup@example.com", "password": "TestPass123!"},
        )
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_login(self, client: AsyncClient):
        # Register first
        await client.post(
            "/api/v1/auth/register",
            json={"email": "login@example.com", "password": "TestPass123!"},
        )
        # Login
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "login@example.com", "password": "TestPass123!"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "login@example.com"

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "wrongpass@example.com", "password": "TestPass123!"},
        )
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "wrongpass@example.com", "password": "WrongPass123!"},
        )
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_refresh_token(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "refresh@example.com", "password": "TestPass123!"},
        )
        # Get refresh token from cookie
        refresh_token = client.cookies.get("refresh_token")
        assert refresh_token
        
        response = await client.post("/api/v1/auth/refresh")
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    @pytest.mark.asyncio
    async def test_logout(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "logout@example.com", "password": "TestPass123!"},
        )
        response = await client.post("/api/v1/auth/logout")
        assert response.status_code == 200
        assert "access_token" not in client.cookies
        assert "refresh_token" not in client.cookies

    @pytest.mark.asyncio
    async def test_get_me(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "me@example.com", "password": "TestPass123!"},
        )
        response = await client.get("/api/v1/users/me")
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "me@example.com"

    @pytest.mark.asyncio
    async def test_delete_me(self, client: AsyncClient):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "delete@example.com", "password": "TestPass123!"},
        )
        response = await client.delete("/api/v1/users/me")
        assert response.status_code == 200
        # Verify user is deleted
        response = await client.get("/api/v1/users/me")
        assert response.status_code == 401