"""TLS certificate inspection using the standard-library ssl module."""

from __future__ import annotations

import socket
import ssl
from datetime import datetime, timezone
from urllib.parse import urlparse

from ..models import SSLResult

_CERT_TIME_FMT = "%b %d %H:%M:%S %Y %Z"


def _name_from(rdn_sequence) -> str:
    """Flatten an x509 name (tuple of tuples) into a readable string."""
    parts = {}
    for rdn in rdn_sequence:
        for key, value in rdn:
            parts[key] = value
    # Prefer common name / organization for readability.
    return parts.get("commonName") or parts.get("organizationName") or str(parts)


def check_ssl(url: str, timeout: int = 15) -> SSLResult:
    """Inspect the TLS certificate served at ``url``.

    Returns an SSLResult; ``uses_https`` is False for plain-HTTP sites.
    """
    parsed = urlparse(url)
    result = SSLResult(uses_https=parsed.scheme == "https")

    if not result.uses_https:
        result.checked = True
        result.error = "Site is served over plain HTTP (no TLS)."
        return result

    host = parsed.hostname or ""
    port = parsed.port or 443
    result.checked = True

    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
    except ssl.SSLCertVerificationError as exc:
        result.valid = False
        result.error = f"Certificate verification failed: {exc.verify_message}"
        return result
    except (ssl.SSLError, socket.timeout, socket.gaierror, OSError) as exc:
        result.valid = False
        result.error = f"TLS connection failed: {exc}"
        return result

    if not cert:
        result.error = "No certificate returned by server."
        return result

    result.valid = True
    result.issuer = _name_from(cert.get("issuer", ()))
    result.subject = _name_from(cert.get("subject", ()))
    result.not_before = cert.get("notBefore", "")
    result.not_after = cert.get("notAfter", "")

    if result.not_after:
        try:
            expires = datetime.strptime(result.not_after, _CERT_TIME_FMT)
            expires = expires.replace(tzinfo=timezone.utc)
            delta = expires - datetime.now(timezone.utc)
            result.days_until_expiry = delta.days
            if delta.days < 0:
                result.valid = False
                result.error = "Certificate has expired."
        except ValueError:
            pass

    return result
