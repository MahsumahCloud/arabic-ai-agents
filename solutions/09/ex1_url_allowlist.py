"""Lesson 09, exercise 1: a link allow-list that tricks cannot slip past.

The agent may open links only on hosts we trust. Comparing strings is not
enough: each line below LOOKS like the club's site, and none of them is.

    https://club.example@evil.example/        the host is evil.example; "club.example" is a user name
    https://club.example.evil.example/        a subdomain of evil.example
    https://evilclub.example/                 ends with "club.example", but is another name
    http://club.example/                      no TLS
    https://club.example:8443/                another port, maybe another service
    javascript:alert(1)                       not a web address at all

So we PARSE the address, then compare the parsed host exactly, or as a real
subdomain (".club.example"), never as a plain suffix.
"""

from __future__ import annotations

from urllib.parse import urlsplit


def allowed_url(url: str, hosts: set[str]) -> tuple[bool, str]:
    """(allowed?, reason). `hosts` holds exact names; "*.name" also allows real subdomains."""
    if not isinstance(url, str) or len(url) > 2000 or any(ch.isspace() for ch in url):
        return False, "not a single clean address"
    try:
        parts = urlsplit(url)
        port = parts.port            # raises ValueError for a bad port
    except ValueError:
        return False, "unreadable address"
    if parts.scheme != "https":
        return False, f"scheme {parts.scheme or 'none'} is not https"
    if parts.username is not None or parts.password is not None:
        return False, "an address with a user name hides its real host"
    if port not in (None, 443):
        return False, f"port {port} is not allowed"
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        return False, "no host"
    try:
        host = host.encode("idna").decode("ascii")   # compare look-alike Unicode names in one form
    except UnicodeError:
        return False, "host name cannot be encoded"
    for allowed in hosts:
        allowed = allowed.lower()
        if allowed.startswith("*."):
            if host.endswith("." + allowed[2:]):
                return True, f"subdomain of {allowed[2:]}"
        elif host == allowed:
            return True, "exact host"
    return False, f"host {host} is not on the list"
