"""Check a real deployment, including a database-backed rejected-login request."""

import argparse
import http.cookiejar
import re
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener


def check(base, timeout=20):
    base = base.rstrip("/")
    parsed = urlsplit(base)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username:
        raise ValueError("Supply an HTTP(S) service URL without credentials.")
    origin = f"{parsed.scheme}://{parsed.netloc}"
    opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def fetch(request, stage):
        try:
            with opener.open(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"{stage}: HTTP {response.status}")
                return response.read()
        except HTTPError as error:
            raise RuntimeError(
                f"{stage}: HTTP {error.code}. Inspect the service exception logs."
            ) from None
        except (OSError, URLError):
            raise RuntimeError(f"{stage}: service unreachable or timed out.") from None

    page = fetch(base + "/", "Login page").decode("utf-8")
    print("PASS: public login page")
    for path in (
        "/static/portal/css/portal.css",
        "/static/portal/js/portal.js",
        "/static/portal/images/rns-logo-hd.webp",
        "/static/portal/images/rns-campus-hd.jpeg",
        "/static/portal/fonts/source-sans-pro-400.ttf",
    ):
        if not fetch(base + path, "Static asset " + path):
            raise RuntimeError("Static asset was empty: " + path)
    print("PASS: CSS, JavaScript, logo, campus image and font")
    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page)
    if not token:
        raise RuntimeError("Login form did not provide a CSRF token.")
    values = {
        "email": "deployment-check-" + uuid.uuid4().hex + "@invalid.example",
        "password": "not-a-real-account",
        "csrfmiddlewaretoken": token.group(1),
    }
    request = Request(
        base + "/accounts/login/",
        data=urlencode(values).encode(),
        headers={"Origin": origin, "Referer": base + "/"},
    )
    result = fetch(request, "Database-backed authentication").decode("utf-8")
    if "Invalid Login Credentials" not in result:
        raise RuntimeError(
            "Rejected-login response was unexpected; authentication is not verified."
        )
    print(
        "PASS: HTTPS/CSRF authentication completed normally for a nonexistent account"
    )
    print(
        "This smoke check does not verify real role credentials or every authenticated workflow."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Deployment base URL")
    parser.add_argument("--timeout", type=int, default=20)
    args = parser.parse_args()
    try:
        check(args.url, args.timeout)
    except (RuntimeError, ValueError) as error:
        raise SystemExit("FAIL: " + str(error))
