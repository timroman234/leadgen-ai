"""Synchronous HTTP client for the FastAPI backend."""

from __future__ import annotations

import httpx
import streamlit as st


class APIClient:
    """Wrapper around httpx for calling the Speed-to-Lead API."""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._headers = {"X-API-Key": api_key}

    def _url(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def _handle(self, resp: httpx.Response) -> dict | list | None:
        if resp.status_code == 204:
            return None
        resp.raise_for_status()
        return resp.json()

    # --- Health ---

    def health(self) -> dict:
        resp = httpx.get(self._url("/api/v1/health"), timeout=5)
        return resp.json()

    # --- Leads ---

    def list_leads(
        self,
        page: int = 1,
        per_page: int = 25,
        status: str | None = None,
        qualification: str | None = None,
    ) -> dict:
        params: dict = {"page": page, "per_page": per_page}
        if status:
            params["status"] = status
        if qualification:
            params["qualification"] = qualification
        resp = httpx.get(
            self._url("/api/v1/leads"),
            headers=self._headers,
            params=params,
            timeout=10,
        )
        return self._handle(resp)

    def get_lead(self, lead_id: str) -> dict:
        resp = httpx.get(
            self._url(f"/api/v1/leads/{lead_id}"),
            headers=self._headers,
            timeout=10,
        )
        return self._handle(resp)

    def submit_webhook(self, payload: dict) -> dict:
        resp = httpx.post(
            self._url("/api/v1/leads/webhook"),
            headers={**self._headers, "Content-Type": "application/json"},
            json=payload,
            timeout=10,
        )
        return self._handle(resp)

    # --- Templates ---

    def list_templates(self) -> list:
        resp = httpx.get(
            self._url("/api/v1/templates"),
            headers=self._headers,
            timeout=10,
        )
        return self._handle(resp)

    def get_template(self, template_id: str) -> dict:
        resp = httpx.get(
            self._url(f"/api/v1/templates/{template_id}"),
            headers=self._headers,
            timeout=10,
        )
        return self._handle(resp)

    def update_template(self, template_id: str, data: dict) -> dict:
        resp = httpx.put(
            self._url(f"/api/v1/templates/{template_id}"),
            headers=self._headers,
            json=data,
            timeout=10,
        )
        return self._handle(resp)

    def create_template(self, data: dict) -> dict:
        resp = httpx.post(
            self._url("/api/v1/templates"),
            headers=self._headers,
            json=data,
            timeout=10,
        )
        return self._handle(resp)

    def test_template(self, template_id: str, sample_data: dict) -> dict:
        resp = httpx.post(
            self._url(f"/api/v1/templates/{template_id}/test"),
            headers=self._headers,
            json={"sample_data": sample_data},
            timeout=10,
        )
        return self._handle(resp)

    # --- Team ---

    def list_team(self) -> list:
        resp = httpx.get(
            self._url("/api/v1/team"),
            headers=self._headers,
            timeout=10,
        )
        return self._handle(resp)

    def get_team_member(self, member_id: str) -> dict:
        resp = httpx.get(
            self._url(f"/api/v1/team/{member_id}"),
            headers=self._headers,
            timeout=10,
        )
        return self._handle(resp)

    def create_team_member(self, data: dict) -> dict:
        resp = httpx.post(
            self._url("/api/v1/team"),
            headers=self._headers,
            json=data,
            timeout=10,
        )
        return self._handle(resp)

    def update_team_member(self, member_id: str, data: dict) -> dict:
        resp = httpx.put(
            self._url(f"/api/v1/team/{member_id}"),
            headers=self._headers,
            json=data,
            timeout=10,
        )
        return self._handle(resp)

    def deactivate_team_member(self, member_id: str) -> None:
        resp = httpx.delete(
            self._url(f"/api/v1/team/{member_id}"),
            headers=self._headers,
            timeout=10,
        )
        resp.raise_for_status()

    # --- Business ---

    def get_business(self) -> dict:
        resp = httpx.get(
            self._url("/api/v1/business"),
            headers=self._headers,
            timeout=10,
        )
        return self._handle(resp)

    def update_business(self, data: dict) -> dict:
        resp = httpx.put(
            self._url("/api/v1/business"),
            headers=self._headers,
            json=data,
            timeout=10,
        )
        return self._handle(resp)

    def test_email(self) -> dict:
        resp = httpx.post(
            self._url("/api/v1/business/test-email"),
            headers=self._headers,
            timeout=15,
        )
        return self._handle(resp)


def get_client() -> APIClient | None:
    """Return the API client from session state, or None if not configured."""
    api_key = st.session_state.get("api_key", "")
    base_url = st.session_state.get("api_url", "http://localhost:8000")
    if not api_key:
        return None
    return APIClient(base_url=base_url, api_key=api_key)
