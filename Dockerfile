FROM astrocrpublic.azurecr.io/runtime:3.4-1

# Install the athlete_analytics package so DAGs can `import athlete_analytics`.
# /usr/local/airflow: the folder inside the image where Astro has already copied
# the project, before this line runs, so that's where pyproject.toml is.
# src/ is NOT mounted into the containers: after changing code in src/ or
# pyproject.toml, rebuild with `astro dev restart`.
RUN pip install --no-cache-dir /usr/local/airflow
