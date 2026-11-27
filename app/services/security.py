from __future__ import annotations

from urllib.parse import urljoin, urlparse

from flask import request


def is_safe_redirect_target(target: str | None) -> bool:
    """Only permit redirects back to this application's own host."""
    if not target:
        return False

    host = urlparse(request.host_url)
    candidate = urlparse(urljoin(request.host_url, target))
    return candidate.scheme in {"http", "https"} and candidate.netloc == host.netloc
