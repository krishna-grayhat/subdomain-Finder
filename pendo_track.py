"""Pendo server-side track event utility."""
import json
import os
import time
import urllib.request

# TODO: Set the PENDO_INTEGRATION_KEY environment variable with your
# Pendo server-side integration key to enable track event delivery.
_INTEGRATION_KEY = os.environ.get("PENDO_INTEGRATION_KEY", "")
_TRACK_URL = "https://data.pendo.io/data/track"


def track(event, properties=None, visitor_id="system", account_id="system"):
    """Send a track event to Pendo. Silently no-ops if the key is not set."""
    if not _INTEGRATION_KEY:
        return
    try:
        payload = json.dumps({
            "type": "track",
            "event": event,
            "visitorId": visitor_id,
            "accountId": account_id,
            "timestamp": int(time.time() * 1000),
            "properties": properties or {},
        }).encode("utf-8")
        req = urllib.request.Request(
            _TRACK_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "x-pendo-integration-key": _INTEGRATION_KEY,
            },
        )
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass
