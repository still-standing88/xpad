from hashlib import file_digest

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, utils


def _signature_padding():
    return padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH)


def sha256_file(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256")


def verify_signed_data(data, signature, public_pem):
    key = serialization.load_pem_public_key(public_pem)
    key.verify(signature, data, _signature_padding(), hashes.SHA256())


def sign_file(path, key_path, signature_path, expected_public_key=None):
    key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if expected_public_key is not None:
        public_format = (serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        expected = serialization.load_pem_public_key(expected_public_key)
        if expected.public_bytes(*public_format) != key.public_key().public_bytes(*public_format):
            raise ValueError("Release key does not match XPad's embedded public key.")
    digest = sha256_file(path).digest()
    signature = key.sign(digest, _signature_padding(), utils.Prehashed(hashes.SHA256()))
    signature_path.write_bytes(signature)
