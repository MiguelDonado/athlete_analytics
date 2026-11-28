# Strava

## Setup

### How it works

#### 1. Create the application

At https://www.strava.com/settings/api we created an application (callback
domain `localhost`). Strava gave us back:

- **Client ID**: public, identifies our application.
- **Client Secret**: private, proves that a request really comes from our
  application.

Together they let our application talk to Strava. But by themselves they give
no access to any user's data.

#### 2. Authorize the application for a user

To fetch a user's data, that user must authorize our application. We open the
authorize endpoint in the browser:

```
https://www.strava.com/oauth/authorize?client_id=<CLIENT_ID>&response_type=code&redirect_uri=http://localhost&approval_prompt=force&scope=read,activity:read_all,profile:read_all
```

Strava asks the user to log in and approve the requested scopes. In a real app
this URL would be hidden behind the UI: the user just clicks a
"Connect with Strava" button and the app makes this call behind the scenes.

#### 3. Authorization code → tokens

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

#### 4. How Strava knows whose data we want

Strava stores in its own database which athlete (and which app and scopes)
each token belongs to. When we call e.g. `GET /athlete` with
`Authorization: Bearer <access_token>`, Strava looks up the token and returns
that athlete's data. No athlete ID is needed in the URL: the token identifies
the user.

#### 5. Keep the refresh token

We store the refresh token in a local file, `include/strava_token.json`.
On each run, `get_access_token()` uses it to get an access token. If Strava
returns a different refresh token, the file is overwritten with the new one
(details below).

### Credentials: where each value is stored

| Value | Stored in | Changes? |
|---|---|---|
| `STRAVA_CLIENT_ID` | `.env` | Never |
| `STRAVA_CLIENT_SECRET` | `.env` | Never |
| `STRAVA_ATHLETE_ID` (optional) | `.env` | Never |
| `refresh_token` | `include/strava_token.json` | Yes, Strava may rotate it on any refresh |
| `AIRFLOW_CONN_ATHLETE_DB` | `.env` | Only if the DB password changes |

#### `AIRFLOW_CONN_ATHLETE_DB`: how the DAG connects to Postgres

```
AIRFLOW_CONN_ATHLETE_DB='postgresql://athlete:<password>@athlete-db:5432/athlete_analytics'
```

- Used by the `athlete_pipeline` DAG (`dags/athlete_pipeline.py`) to write to the
  bronze tables.
- The name doesn't appear in the code. The DAG only uses the connection id,
  `CONN_ID = "athlete_db"` (e.g. `PostgresHook(postgres_conn_id=CONN_ID)`).
  Airflow looks for an environment variable called `AIRFLOW_CONN_` + the id in
  uppercase, and connects with the URL in it.

#### `.env`: values that never change

- Plain file on disk, loaded as environment variables by `astro dev start`.
  For local runs, `strava_client.py` loads it with `load_dotenv()`.
- Only **read** by the code, never written.
- Listed in `.gitignore` so it is never committed.

#### `include/strava_token.json`: the value that changes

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

#### Access token: not stored

- `get_access_token()` sends the refresh token to Strava on every call.
- Strava returns the **same access token** if it is still valid for more than
  **1 hour**. Only when it expires in less than 1 hour (or has already expired)
  does Strava return a **new** one, valid for 6 hours.
- Because Strava already handles this, **we don't store the access token**
  anywhere. Each task calls `get_access_token()` once at the start and reuses
  the result for all its API calls.

### Why a file and not Airflow Variables?

1. **The package stays independent from Airflow.** `strava_client.py` doesn't
   import Airflow, so it can be run and tested locally with just `uv`.
2. **Variables can be deleted.** They live in Airflow's metadata DB, which is
   wiped by `astro dev kill`. The file survives.
3. **Anyone with UI access can see Variables.** The file is never shown in the
   Airflow UI.

## Data

### Streams

**Streams** are the raw time-series of a single activity: what the watch or
bike computer recorded during the workout, usually about one sample per second.

- An activity summary (`/athlete/activities`) gives **totals**: distance,
  average HR, moving time…
- Streams give the **full curve** behind those numbers, sample by sample.

```python
strava_get(f"/activities/{activity_id}/streams", token,
           keys="time,heartrate,distance,altitude", key_by_type="true")
```

The response has one array per stream type. All arrays have the same length,
so index `i` in each one is the same moment:

```python
{
  "time":      {"data": [0, 1, 2, 3, ...]},              # seconds since start
  "heartrate": {"data": [98, 101, 105, 110, ...]},       # bpm
  "distance":  {"data": [0.0, 2.8, 5.9, 9.1, ...]},      # meters
  "altitude":  {"data": [12.4, 12.4, 12.5, 12.7, ...]},  # meters
}
```

That maps to a table with one row per second:
`time | heartrate | distance | altitude | ...`.

#### Response format: we use `key_by_type=true`

With `key_by_type=true` the response is a **dict keyed by stream type**. This
maps directly to columns. Without it, Strava returns a list of streams, each
with an extra `type` field.

Each stream is a dict with the same 4 elements:

```python
{
  "heartrate": {
    "data": [98, 101, 105, ...],   # the values, one per sample
    "series_type": "distance",
    "original_size": 7038,
    "resolution": "high"
  },
  "time": {...},
  "distance": {...},
  ...
}
```

| Element | Meaning | Do we keep it? |
|---|---|---|
| `data` | The actual values. All streams have the same length, so index `i` is the same moment in every stream | **Yes, this is the only one we use** |
| `series_type` | Base series used when the stream is downsampled (`distance` or `time`) | No |
| `original_size` | Total number of samples in the activity | No |
| `resolution` | `low` (≈100 points), `medium` (≈1,000), `high` (all samples) | No |

**`series_type` only matters at a lower resolution.** To reduce e.g. 7,038
samples to ≈100, Strava has to choose which points to keep:

- `series_type=distance`: keeps a point every *x* meters.
- `series_type=time`: keeps a point every *x* seconds/minutes.

We fetch full resolution (`high`), so nothing is downsampled and
`series_type` has no effect.

Streams the device didn't record (e.g. `watts` without a power meter, `temp`
without a temperature sensor) are left out of the response. Strava always
includes `distance`, even if not requested.

#### Stream types

| Key | Meaning |
|---|---|
| `time` | Seconds since start |
| `distance` | Meters covered so far |
| `latlng` | GPS `[lat, lng]` pairs |
| `altitude` | Elevation (m) |
| `velocity_smooth` | Speed (m/s), smoothed |
| `heartrate` | bpm, needs a heart-rate sensor |
| `cadence` | Steps or pedal revolutions per minute |
| `watts` | Power, needs a power meter |
| `temp` | Temperature (°C) |
| `moving` | `true` when moving, `false` when stopped |
| `grade_smooth` | Slope (%) |

- Strava only returns the streams the device actually recorded (e.g. no
  `watts` without a power meter).
- Manual activities have no streams: the endpoint returns 404.

#### What they're useful for

- Heart-rate zones: time spent in each zone
- Pace or power curves: best 1 km, best 5 min power
- Cardiac drift: heart rate rising over a long run at the same pace
- Maps and elevation profiles
- Custom splits

#### Cost

Streams take **one request per activity**. Downloading the full history can
hit the rate limit (100 reads per 15 minutes, 1,000 per day), so the first
download has to be spread over several runs. After that, only fetch streams for
new activities.
