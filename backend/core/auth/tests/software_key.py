"""A security key made of code. It signs like a real one and can also misbehave on request."""

import os
from typing import Any

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.hashes import SHA256
from fido2.cose import ES256
from fido2.utils import sha256, websafe_encode
from fido2.webauthn import (
    Aaguid,
    AttestationObject,
    AttestedCredentialData,
    AuthenticatorData,
    CollectedClientData,
)

PANEL = "http://localhost:3000"
FLAG = AuthenticatorData.FLAG


class SoftwareKey:
    def __init__(self, *, origin: str = PANEL, verifies_person: bool = True) -> None:
        self._private_key = ec.generate_private_key(ec.SECP256R1())
        self.credential_id = os.urandom(16)
        self.origin = origin
        self.verifies_person = verifies_person
        self.counter = 0

    def credential_data(self) -> AttestedCredentialData:
        public_key = ES256.from_cryptography_key(self._private_key.public_key())  # type: ignore[no-untyped-call]  # why: fido2 has no types here
        return AttestedCredentialData.create(Aaguid.NONE, self.credential_id, public_key)

    def register(self, options: dict[str, Any]) -> dict[str, Any]:
        public = options["publicKey"]
        data = self._authenticator_data(public["rp"]["id"], self.credential_data())
        client = CollectedClientData.create("webauthn.create", public["challenge"], self.origin)
        attestation = AttestationObject.create("none", data, {})
        return self._answer({"attestationObject": attestation, "clientDataJSON": client})

    def sign(self, options: dict[str, Any]) -> dict[str, Any]:
        public = options["publicKey"]
        self.counter += 1
        data = self._authenticator_data(public["rpId"])
        client = CollectedClientData.create("webauthn.get", public["challenge"], self.origin)
        signature = self._private_key.sign(data + client.hash, ec.ECDSA(SHA256()))
        return self._answer(
            {"authenticatorData": data, "clientDataJSON": client, "signature": signature}
        )

    def _authenticator_data(self, rp_id: str, credential: bytes = b"") -> AuthenticatorData:
        flags = FLAG.UP | (FLAG.UV if self.verifies_person else FLAG(0))
        if credential:
            flags |= FLAG.AT
        data: AuthenticatorData = AuthenticatorData.create(
            sha256(rp_id.encode()), flags, self.counter, credential
        )
        return data

    def _answer(self, response: dict[str, bytes]) -> dict[str, Any]:
        identifier = websafe_encode(self.credential_id)
        return {
            "id": identifier,
            "rawId": identifier,
            "type": "public-key",
            "response": {name: websafe_encode(value) for name, value in response.items()},
            "clientExtensionResults": {},
        }
