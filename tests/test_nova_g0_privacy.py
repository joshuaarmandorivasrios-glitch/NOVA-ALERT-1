import unittest

from nova_g0.privacy import scan_sensitive_metadata, scan_sensitive_text


class SensitiveTextScanTests(unittest.TestCase):
    def test_detects_email_and_phone_without_returning_values(self):
        findings = scan_sensitive_text(
            "Escríbeme a persona@example.org o llama al +1 (555) 123-4567."
        )
        self.assertEqual(findings, ("possible_personal_contact",))
        self.assertNotIn("persona@example.org", str(findings))
        self.assertNotIn("555", str(findings))

    def test_detects_secret_assignments_without_exposing_secret(self):
        secret = "super-secret-value-12345"
        findings = scan_sensitive_text(f"api_key={secret}")
        self.assertEqual(findings, ("possible_credential",))
        self.assertNotIn(secret, str(findings))

    def test_detects_bearer_and_known_provider_tokens(self):
        findings = scan_sensitive_text(
            "Authorization: Bearer abcdefghijklmnopqrstuvwxyz012345 "
            "ghp_abcdefghijklmnopqrstuvwxyz123456"
        )
        self.assertEqual(findings, ("possible_credential",))

    def test_detects_private_key_headers(self):
        findings = scan_sensitive_text(
            "-----BEGIN OPENSSH PRIVATE KEY-----\nredacted\n"
        )
        self.assertEqual(findings, ("private_key_material",))

    def test_returns_multiple_categories_without_content(self):
        findings = scan_sensitive_text(
            "mail persona@example.org; password=hunter2-secret-value; "
            "-----BEGIN PRIVATE KEY-----"
        )
        self.assertEqual(
            findings,
            ("possible_personal_contact", "private_key_material", "possible_credential"),
        )

    def test_ordinary_text_is_not_flagged(self):
        self.assertEqual(
            scan_sensitive_text("La inteligencia artificial aprende patrones del lenguaje."),
            (),
        )

    def test_metadata_scan_rejects_embedded_contact_and_credentials(self):
        findings = scan_sensitive_metadata({
            "document_id": "safe-id",
            "source_title": "Contacto persona@example.org",
            "source_url": "https://example.org/data?access_token=secret-token-value-123",
            "reviewer_id": "reviewer:qa-01",
        })
        self.assertEqual(
            findings,
            ("possible_personal_contact", "possible_credential"),
        )
        self.assertNotIn("persona@example.org", str(findings))
        self.assertNotIn("secret-token-value-123", str(findings))

    def test_rejects_non_string_input(self):
        with self.assertRaises(TypeError):
            scan_sensitive_text(None)


if __name__ == "__main__":
    unittest.main()
