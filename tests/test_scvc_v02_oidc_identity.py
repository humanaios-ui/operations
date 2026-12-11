"""Fail-closed tests for the GitHub-signed SCVC witness identity contract."""
import base64
import json
import os
import unittest
from unittest.mock import patch

from experiments.scvc_v02 import oidc_identity as oidc


def part(value):
    raw = json.dumps(value, sort_keys=True).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


class OidcNegativeTests(unittest.TestCase):
    def setUp(self):
        self.context = {"checkout_sha": "a" * 40, "run_id": 555, "run_attempt": 1}
        self.header = {"alg": "none", "kid": "unknown"}
        self.payload = {"iss": oidc.ISSUER, "aud": oidc.AUDIENCE}

    def supplied(self):
        return part(self.header) + "." + part(self.payload) + ".AA"

    def test_unsigned_algorithm_rejected(self):
        with self.assertRaises(oidc.IdentityError):
            oidc.verify_token(self.supplied(), {"keys": []}, self.context)

    def test_incomplete_token_rejected(self):
        with self.assertRaises(oidc.IdentityError):
            oidc.verify_token("not-a-token", {"keys": []}, self.context)

    def test_unrecognized_key_rejected(self):
        self.header["alg"] = "RS256"
        with self.assertRaises(oidc.IdentityError):
            oidc.verify_token(self.supplied(), {"keys": []}, self.context)

    def test_bad_jwks_rejected(self):
        self.header["alg"] = "RS256"
        with self.assertRaises(oidc.IdentityError):
            oidc.verify_token(self.supplied(), {"keys": "not-a-list"}, self.context)

    def test_no_oidc_permission_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(oidc.IdentityError):
                oidc.verify_current_workflow(self.context)

    def test_token_request_url_cannot_be_untrusted_host(self):
        with self.assertRaises(oidc.IdentityError):
            oidc._get_json("https://example.com/tokens", bearer="synthetic")

    def test_jwks_url_pinned(self):
        with self.assertRaises(oidc.IdentityError):
            oidc._get_json("https://example.com/keys")


class OidcSignedLifecycleE5Tests(unittest.TestCase):
    """Synthetic RSA issuer only. No real GitHub token or provider trust."""
    @classmethod
    def setUpClass(cls):
        from cryptography.hazmat.primitives.asymmetric import rsa
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pub = cls.key.public_key().public_numbers()
        def integer(n):
            return base64.urlsafe_b64encode(n.to_bytes((n.bit_length()+7)//8, "big")).decode().rstrip("=")
        cls.jwks = {"keys": [{"kid": "fixture-key", "kty": "RSA", "use": "sig",
                             "n": integer(pub.n), "e": integer(pub.e)}]}

    def setUp(self):
        self.now = 1796569200
        self.ctx = {"checkout_sha": "a"*40, "run_id": 555, "run_attempt": 1}
        self.claims = {"iss": oidc.ISSUER, "aud": oidc.AUDIENCE,
                       "repository": oidc.REPO, "ref": "refs/heads/main",
                       "sub": "repo:humanaios-ui/operations:ref:refs/heads/main",
                       "workflow_ref": oidc.WORKFLOW_REF, "sha": "a"*40,
                       "run_id": "555", "run_attempt": "1",
                       "iat": self.now, "nbf": self.now, "exp": self.now+120}

    def token(self, claims=None, key=None):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import padding
        message = part({"alg": "RS256", "kid": "fixture-key"}) + "." + part(claims if claims is not None else self.claims)
        sig = (key or self.key).sign(message.encode("ascii"), padding.PKCS1v15(), hashes.SHA256())
        return message + "." + base64.urlsafe_b64encode(sig).decode().rstrip("=")

    def test_signed_fixture_identity_and_wrong_key(self):
        result = oidc.verify_token(self.token(), self.jwks, self.ctx, now=self.now)
        self.assertTrue(result["identity_verified"])
        self.assertEqual(result["subject_head_sha"], self.ctx["checkout_sha"])
        with self.assertRaises(oidc.IdentityError):
            oidc.verify_token(self.token(key=self.other_key), self.jwks, self.ctx, now=self.now)

    def test_signed_expired_future_and_wrong_run(self):
        jwt = self.token()
        for moment in (self.now+151, self.now-61):
            with self.assertRaises(oidc.IdentityError):
                oidc.verify_token(jwt, self.jwks, self.ctx, now=moment)
        for field, value in (("run_id", 556), ("run_attempt", 2), ("checkout_sha", "b"*40)):
            with self.assertRaises(oidc.IdentityError):
                oidc.verify_token(jwt, self.jwks, dict(self.ctx, **{field: value}), now=self.now)
        for field, value in (("aud", "other"), ("repository", "other/repo"), ("exp", self.now+901)):
            with self.assertRaises(oidc.IdentityError):
                oidc.verify_token(self.token(dict(self.claims, **{field: value})), self.jwks, self.ctx, now=self.now)

    def test_identity_verifier_is_not_delivery_replay_guard(self):
        jwt = self.token()
        first = oidc.verify_token(jwt, self.jwks, self.ctx, now=self.now)
        second = oidc.verify_token(jwt, self.jwks, self.ctx, now=self.now+1)
        self.assertEqual(first, second)
        # Expected limitation: valid same-run identity can be checked twice.
        # A separate persistent delivery ID/nonce guard must prevent repeat actions.
        # This does not establish any production event origin or permission.


if __name__ == "__main__":
    unittest.main()
