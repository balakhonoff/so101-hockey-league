"""REST client with fixed origin. Never forward credentials on redirects."""

import json
import os
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(route, body=None, *, method=None, content_type="application/json"):
    req = urllib.request.Request(
        "https://api.cyberwave.com/api/v1/" + route,
        method=method,
        data=body
        if body is None or isinstance(body, bytes)
        else json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["CYBERWAVE_API_KEY"],
            "Content-Type": content_type,
        },
    )
    with urllib.request.build_opener(NoRedirect).open(req, timeout=75) as response:
        return json.loads(response.read() or b"{}")
