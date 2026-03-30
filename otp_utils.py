"""
otp_utils.py  –  OTP generation & validation helpers
In production, replace send_otp() with a real SMS gateway call
(Twilio, MSG91, Fast2SMS, etc.)
"""

import random
import time

# Store active OTPs: { phone: (otp_string, expiry_timestamp) }
_otp_store: dict[str, tuple[str, float]] = {}
OTP_VALID_SECONDS = 300   # 5 minutes


def generate_otp(phone: str) -> str:
    """Generate a 6-digit OTP, store it, and return the code."""
    otp = f"{random.randint(0, 999999):06d}"
    expiry = time.time() + OTP_VALID_SECONDS
    _otp_store[phone] = (otp, expiry)
    return otp


def send_otp(phone: str, otp: str) -> bool:
    """
    Send OTP to customer phone.
    Replace the body of this function with a real SMS API call.
    Returns True on success.
    """
    # ── Stub: just print to console ──────────────────────────────────
    print(f"[OTP] Sending {otp} to {phone}")
    # Example with Fast2SMS (uncomment & fill API key):
    # import requests
    # resp = requests.post(
    #     "https://www.fast2sms.com/dev/bulkV2",
    #     headers={"authorization": "YOUR_API_KEY"},
    #     data={"route":"otp","variables_values":otp,"numbers":phone},
    # )
    # return resp.json().get("return") is True
    return True


def validate_otp(phone: str, entered: str) -> bool:
    """Return True if the entered OTP matches and has not expired."""
    record = _otp_store.get(phone)
    if not record:
        return False
    stored_otp, expiry = record
    if time.time() > expiry:
        del _otp_store[phone]
        return False
    if entered.strip() == stored_otp:
        del _otp_store[phone]   # single-use
        return True
    return False
