FROM astrocrpublic.azurecr.io/runtime:3.4-1

# Install the package editable (-e): it stays in src/, so strava_client.py still finds
# include/strava_token.json next to it. A normal install would move it to site-packages.
RUN pip install --no-cache-dir -e /usr/local/airflow
