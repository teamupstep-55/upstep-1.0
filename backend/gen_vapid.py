"""Run once:  python gen_vapid.py   then paste the 3 lines it prints into backend/.env and into Render's Environment tab."""
import base64

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid

v = Vapid()
v.generate_keys()
b64 = lambda raw: base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
pub = b64(v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
priv = b64(v.private_key.private_numbers().private_value.to_bytes(32, "big"))
print(f"VAPID_PUBLIC_KEY={pub}")
print(f"VAPID_PRIVATE_KEY={priv}")
print("VAPID_SUBJECT=mailto:team.upstep@gmail.com")