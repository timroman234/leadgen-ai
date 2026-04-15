import pytest

from app.models.business import DEFAULT_FIELD_MAPPING
from app.services.intake import normalize_payload, strip_html


class TestStripHtml:
    def test_strips_tags(self):
        assert strip_html("<p>Hello</p>") == "Hello"

    def test_strips_nested_tags(self):
        assert strip_html("<div><b>Bold</b> text</div>") == "Bold text"

    def test_no_tags_unchanged(self):
        assert strip_html("plain text") == "plain text"

    def test_strips_script_tags(self):
        result = strip_html('<script>alert("xss")</script>Hello')
        assert "script" not in result
        assert "Hello" in result


class TestNormalizePayload:
    def test_maps_default_fields(self):
        payload = {
            "firstName": "Maria",
            "lastName": "Garcia",
            "email": "maria@test.com",
            "phone": "+1-555-0123",
            "company_name": "Acme Corp",
            "title": "VP of Operations",
            "inquiry": "Need help with CRM.",
        }
        canonical, custom = normalize_payload(payload, DEFAULT_FIELD_MAPPING)

        assert canonical["first_name"] == "Maria"
        assert canonical["last_name"] == "Garcia"
        assert canonical["email"] == "maria@test.com"
        assert canonical["phone"] == "+1-555-0123"
        assert canonical["company"] == "Acme Corp"
        assert canonical["job_title"] == "VP of Operations"
        assert canonical["message"] == "Need help with CRM."

    def test_unmapped_fields_in_custom(self):
        payload = {
            "email": "test@test.com",
            "source_page": "https://example.com/contact",
            "utm_source": "google",
        }
        canonical, custom = normalize_payload(payload, DEFAULT_FIELD_MAPPING)

        assert canonical["email"] == "test@test.com"
        assert "source_page" in custom
        assert custom["source_page"] == "https://example.com/contact"
        assert custom["utm_source"] == "google"

    def test_first_alias_wins(self):
        payload = {
            "email": "first@test.com",
            "email_address": "second@test.com",
        }
        canonical, custom = normalize_payload(payload, DEFAULT_FIELD_MAPPING)
        assert canonical["email"] == "first@test.com"
        assert custom["email_address"] == "second@test.com"

    def test_html_stripped_from_values(self):
        payload = {
            "email": "test@test.com",
            "message": "<p>Hello <b>world</b></p>",
        }
        canonical, custom = normalize_payload(payload, DEFAULT_FIELD_MAPPING)
        assert canonical["message"] == "Hello world"

    def test_empty_payload_returns_empty_canonical(self):
        canonical, custom = normalize_payload({}, DEFAULT_FIELD_MAPPING)
        assert canonical == {}
        assert custom == {}

    def test_missing_optional_fields_not_in_canonical(self):
        payload = {"email": "test@test.com"}
        canonical, custom = normalize_payload(payload, DEFAULT_FIELD_MAPPING)
        assert "first_name" not in canonical
        assert "phone" not in canonical
