"""Check the effective production Compose configuration without logging secret values."""

import ipaddress
import json
import sys
from urllib.parse import urlsplit


def https_origin(value):
    try:
        url = urlsplit(value or "")
        port = url.port
    except ValueError:
        return None
    host = url.hostname
    if url.scheme != "https" or not host or url.username is not None or url.password is not None:
        return None
    if url.path not in ("", "/") or url.query or url.fragment or host == "localhost" or host.endswith(".localhost"):
        return None
    try:
        address = ipaddress.ip_address(host)
        if address.is_loopback or address.is_unspecified:
            return None
    except ValueError:
        if "." not in host:
            return None
    return (host, port or 443)


def check(services):
    errors = []
    frontend = services.get("frontend", {}).get("environment") or {}
    backend = services.get("backend", {}).get("environment") or {}
    worker = services.get("worker", {}).get("environment") or {}

    origin = https_origin(frontend.get("NEXT_PUBLIC_APP_URL"))
    if not origin:
        errors.append("frontend NEXT_PUBLIC_APP_URL must be the public HTTPS origin")
    if not origin or https_origin(frontend.get("BETTER_AUTH_URL")) != origin:
        errors.append("frontend BETTER_AUTH_URL must match the public HTTPS origin")
    origins = (backend.get("CORS_ORIGINS") or "").split(",")
    if not origin or origin not in {https_origin(item.strip()) for item in origins}:
        errors.append("backend CORS_ORIGINS must include the frontend HTTPS origin")

    auth_secret = frontend.get("BETTER_AUTH_SECRET") or ""
    shared_secret = frontend.get("BACKEND_AUTH_SECRET") or ""
    if len(auth_secret) < 32 or auth_secret == "vidrio_dev_secret_change_in_production":
        errors.append("frontend BETTER_AUTH_SECRET needs a non-default secret of at least 32 characters")
    if len(shared_secret) < 32 or shared_secret != backend.get("BACKEND_AUTH_SECRET"):
        errors.append("frontend and backend must share a BACKEND_AUTH_SECRET of at least 32 characters")

    for service, env in (("backend", backend), ("worker", worker)):
        if env.get("MEDIA_STORAGE") != "s3" or not env.get("MEDIA_S3_BUCKET"):
            errors.append(f"{service} must select S3 storage and set MEDIA_S3_BUCKET")
        endpoint = env.get("MEDIA_S3_ENDPOINT")
        if endpoint and not https_origin(endpoint):
            errors.append(f"{service} MEDIA_S3_ENDPOINT must be the browser-reachable HTTPS S3 origin")
        if env.get("LLM") == "openrouter:openrouter/free" and env.get("OPENROUTER_FALLBACK_MODEL") != "openrouter/free":
            errors.append(f"{service} must set OPENROUTER_FALLBACK_MODEL=openrouter/free when using the free router")

    storage_keys = ("MEDIA_S3_BUCKET", "MEDIA_S3_ENDPOINT", "MEDIA_S3_PREFIX", "MEDIA_S3_REGION")
    for name in storage_keys:
        if (backend.get(name) or "") != (worker.get(name) or ""):
            errors.append(f"backend and worker must agree on {name}")
    return errors


def main():
    try:
        services = json.load(sys.stdin)["services"]
        errors = check(services)
    except (KeyError, TypeError, AttributeError, ValueError):
        print("Expected the resolved JSON from docker compose config --format json.", file=sys.stderr)
        return 2
    for error in errors:
        print(f"FAIL: {error}", file=sys.stderr)
    if errors:
        return 1
    print("Production configuration checks passed. Verify the staged services before switching traffic.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
