"""Small JSON client for the ClipRelay API (Python 3.9+)."""
import json
import os
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "https://cliprelayai.com/v1"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(path, payload=None, *, public=False):
    headers = {"Accept": "application/json"}
    if not public:
        key = os.environ.get("CLIPRELAY_API_KEY", "").strip()
        if not key:
            raise ValueError("Set CLIPRELAY_API_KEY before submitting.")
        headers["Authorization"] = "Bearer " + key
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    req = Request(BASE + path, data=data, headers=headers)
    with build_opener(NoRedirect()).open(req, timeout=300) as response:
        return json.load(response)
