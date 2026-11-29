import json
import os

import requests
from dotenv import load_dotenv

from athlete_analytics.config import TOKEN_FILE

load_dotenv()

API_BASE = "https://www.strava.com/api/v3"
TOKEN_URL = "https://www.strava.com/oauth/token"


def get_access_token() -> str:
    """Exchange the refresh token (stored in TOKEN_FILE) for a fresh access token
    and check if there is a new refresh token, in that case save it."""
    # The access token is not stored: Strava returns the same one while it is
    # valid for more than 1 hour, and only issues a new one when it expires sooner.
    refresh_token = json.loads(TOKEN_FILE.read_text())["refresh_token"]

    resp = requests.post(TOKEN_URL, data={
        "client_id": os.environ["STRAVA_CLIENT_ID"],
        "client_secret": os.environ["STRAVA_CLIENT_SECRET"],
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
    })
    # If the response has an error status code, it raises an exception in Python
    resp.raise_for_status()
    data = resp.json()

    # Strava may rotate the refresh token; keep the latest one.
    if data["refresh_token"] != refresh_token:
        TOKEN_FILE.write_text(json.dumps({"refresh_token": data["refresh_token"]}))

    return data["access_token"]


def strava_get(path: str, access_token: str, **params):
    """GET an API endpoint, e.g. strava_get("/athlete", token)."""
    resp = requests.get(
        f"{API_BASE}{path}",
        headers={"Authorization": f"Bearer {access_token}"},
        # Example: per_page, page, include_all_efforts (as query parameters)
        # query parameter: attached at the end of the url
        # path parameter: identify a specific resource
        params=params,
    )

    # If the response has an error status code, it raises an exception in Python
    resp.raise_for_status()
    return resp.json()
