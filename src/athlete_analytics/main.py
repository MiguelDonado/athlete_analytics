from athlete_analytics.strava_client import get_access_token, strava_get


def main():
    token = get_access_token()
    profile = strava_get("/athlete", token)
    print(profile)


if __name__ == "__main__":
    main()
