# Setup notes

## Strava API setup: how it works

### 1. Create the application

At https://www.strava.com/settings/api we created an application (callback
domain `localhost`). Strava gave us back:

- **Client ID**: public, identifies our application.
- **Client Secret**: private, proves that a request really comes from our
  application.

Together they let our application talk to Strava. But by themselves they give
no access to any user's data.

### 2. Authorize the application for a user

To fetch a user's data, that user must authorize our application. We open the
authorize endpoint in the browser:

```
https://www.strava.com/oauth/authorize?client_id=<CLIENT_ID>&response_type=code&redirect_uri=http://localhost&approval_prompt=force&scope=read,activity:read_all,profile:read_all
```

Strava asks the user to log in and approve the requested scopes. In a real app
this URL would be hidden behind the UI: the user just clicks a
"Connect with Strava" button and the app makes this call behind the scenes.

### 3. Authorization code → tokens

After approval, Strava redirects to `http://localhost/?code=...`. That **code**
is single-use and expires in minutes. We exchange it (together with the
Client ID and Client Secret) for that user's tokens:

```bash
curl -X POST https://www.strava.com/oauth/token \
  -d client_id=<CLIENT_ID> -d client_secret=<CLIENT_SECRET> \
  -d code=<CODE> -d grant_type=authorization_code
```

The response contains:

- **access_token**: sent on every API call, valid for 6 hours.
- **refresh_token**: long-lived, used to get new access tokens.
- `athlete`: the user's profile.

### 4. How Strava knows whose data we want

Strava stores in its own database which athlete (and which app and scopes)
each token belongs to. When we call e.g. `GET /athlete` with
`Authorization: Bearer <access_token>`, Strava looks up the token and returns
that athlete's data. No athlete ID is needed in the URL: the token identifies
the user.

### 5. Keep the refresh token

We store the refresh token in a local file, `include/strava_token.json`.
On each run, `get_access_token()` uses it to get an access token. If Strava
returns a different refresh token, the file is overwritten with the new one
(details below).

## Strava credentials: where each value is stored

| Value | Stored in | Changes? |
|---|---|---|
| `STRAVA_CLIENT_ID` | `.env` | Never |
| `STRAVA_CLIENT_SECRET` | `.env` | Never |
| `STRAVA_ATHLETE_ID` (optional) | `.env` | Never |
| `refresh_token` | `include/strava_token.json` | Yes, Strava may rotate it on any refresh |

### `.env`: values that never change

- Plain file on disk, loaded as environment variables by `astro dev start`.
  For local runs, pass it with `uv run --env-file .env ...`.
- Only **read** by the code, never written.
- Listed in `.gitignore` so it is never committed.

### `include/strava_token.json`: the value that changes

```json
{"refresh_token": "<your_refresh_token>"}
```

- Our code both **reads and writes** it: on each token refresh, if Strava
  returns a different refresh token, `get_access_token()` overwrites the file.
- `include/` is mounted into the Astro containers
  (`/usr/local/airflow/include`), so **local runs and Airflow runs use the same
  file**. There is only one copy of the token, so it can't go stale on either
  side. This matters because once Strava rotates the refresh token, the old
  one stops working.
- It is a plain file on disk, so it survives `astro dev kill`.
- Listed in `.gitignore` so it is never committed.
- First time: create the file by hand with the `refresh_token` from the OAuth
  code exchange. If it's ever lost or invalid, redo the OAuth authorize + code
  exchange.

### Access token: not stored

- `get_access_token()` sends the refresh token to Strava on every call.
- Strava returns the **same access token** if it is still valid for more than
  **1 hour**. Only when it expires in less than 1 hour (or has already expired)
  does Strava return a **new** one, valid for 6 hours.
- Because Strava already handles this, **we don't store the access token**
  anywhere. Each task calls `get_access_token()` once at the start and reuses
  the result for all its API calls.

## Why a file and not Airflow Variables?

1. **The package stays independent from Airflow.** `strava_client.py` doesn't
   import Airflow, so it can be run and tested locally with just `uv`.
2. **Variables can be deleted.** They live in Airflow's metadata DB, which is
   wiped by `astro dev kill`. The file survives.
3. **Anyone with UI access can see Variables.** The file is never shown in the
   Airflow UI.
