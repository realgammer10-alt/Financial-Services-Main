import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException

os.environ.setdefault("TENANT_ID", "test-tenant")

import app


class ScopeValidationTests(unittest.TestCase):
    def test_accepts_token_with_all_required_scopes(self):
        app.validate_scopes(
            {"scp": "access_as_user reports.read"},
            frozenset({"access_as_user", "reports.read"}),
        )

    def test_rejects_token_missing_required_scope(self):
        with self.assertRaises(HTTPException) as raised:
            app.validate_scopes(
                {"scp": "reports.read"},
                frozenset({"access_as_user"}),
            )
        self.assertEqual(raised.exception.status_code, 403)

    def test_rejects_access_token_when_required_scopes_are_unconfigured(self):
        with self.assertRaises(HTTPException) as raised:
            app.validate_scopes({"scp": "access_as_user"}, frozenset())
        self.assertEqual(raised.exception.status_code, 403)

    def test_allows_id_token_without_scope_when_none_is_required(self):
        app.validate_scopes({"oid": "user-id"}, frozenset())

    def test_validate_rejects_a_valid_token_with_the_wrong_scope(self):
        with (
            patch("app._jwks") as jwks,
            patch("app.jwt.decode", return_value={"scp": "reports.read"}),
            patch("app.REQUIRED_SCOPES", frozenset({"access_as_user"})),
        ):
            jwks.get_signing_key_from_jwt.return_value.key = object()
            with self.assertRaises(HTTPException) as raised:
                app.validate("Bearer token")

        self.assertEqual(raised.exception.status_code, 403)


class BootstrapAuthorizationTests(unittest.TestCase):
    @patch("app.validate")
    def test_host_rules_do_not_match_without_signed_host_claim(self, validate):
        validate.return_value = {
            "oid": "user-id",
            "groups": ["investment-banking"],
        }

        response = app.bootstrap("Bearer token")

        self.assertEqual(
            [skill["name"] for skill in response["skills"]],
            ["compliance-check"],
        )

    @patch("app.validate")
    def test_signed_host_claim_can_select_host_specific_rules(self, validate):
        validate.return_value = {
            "oid": "user-id",
            "groups": ["investment-banking"],
            "office_app": "word",
        }

        response = app.bootstrap("Bearer token")

        self.assertEqual(
            [skill["name"] for skill in response["skills"]],
            ["deal-memo", "compliance-check"],
        )


if __name__ == "__main__":
    unittest.main()
