"""
ScreenshotFreeAPI — Webhook signature verification.

When the ScreenshotFreeAPI delivers a webhook to your server it signs the raw
request body with your webhook secret using HMAC-SHA-256 and sends the
hex digest in the ``X-ScreenshotFree-Signature`` header.

Use :func:`verify_webhook_signature` inside your webhook handler to confirm
the payload was sent by ScreenshotFreeAPI and has not been tampered with.

Example (Flask)::

    from flask import Flask, request, abort
    from screenshotfreeapi.webhooks import verify_webhook_signature

    app = Flask(__name__)
    WEBHOOK_SECRET = "whsec_..."

    @app.post("/webhook")
    def handle():
        raw_body = request.get_data(as_text=True)
        signature = request.headers.get("X-ScreenshotFree-Signature", "")
        if not verify_webhook_signature(raw_body, signature, WEBHOOK_SECRET):
            abort(400, "Invalid signature")
        event = request.get_json()
        # ... process event ...
        return "", 200
"""

import hashlib
import hmac


def verify_webhook_signature(raw_body: str, signature: str, secret: str) -> bool:
    """
    Verify a ScreenshotFreeAPI webhook signature.

    The server signs the raw JSON body string with your webhook secret using
    HMAC-SHA-256 and places the lower-case hex digest in the
    ``X-ScreenshotFree-Signature`` response header.

    This function recomputes the expected signature and uses a constant-time
    comparison (``hmac.compare_digest``) to prevent timing-based attacks.

    Parameters
    ----------
    raw_body:
        The raw request body exactly as received from the HTTP request — **do
        not parse or decode it first**.  Any whitespace or ordering change will
        invalidate the signature.
    signature:
        The value of the ``X-ScreenshotFree-Signature`` header from the request.
    secret:
        Your webhook signing secret (obtained from the ScreenshotFreeAPI dashboard or
        API response).  This must match the secret the server used to sign the
        payload.

    Returns
    -------
    bool
        ``True`` if the signature is valid; ``False`` otherwise.

    Examples
    --------
    >>> verify_webhook_signature('{"jobId":"abc"}', "deadbeef...", "my-secret")
    True
    """
    expected = hmac.new(
        secret.encode("utf-8"),
        raw_body.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, signature)
