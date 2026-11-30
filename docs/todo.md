just ignore the weather for now
failure_modes
logging
what to do with very small laps
singular/customized tests...ap
apply some useful mathematical concept. 

## Moving to AWS S3
Option A (my recommendation): S3 as the landing zone, Postgres keeps a loaded copy

Companies often do it this way. Raw files land in S3, then get loaded into the warehouse:

Strava API ──> S3 (raw JSON files, kept forever) ──> Postgres bronze ──> dbt silver/gold

- load_activities writes each response to S3, for example s3://<bucket>/strava/activity/{activity_id}.json and .../activity_stream/{activity_id}.json.
- A new task reads those files from S3 and inserts them into the bronze tables you already have.
- dbt and silver stay exactly as they are. Nothing you just built breaks.
- S3 becomes your real source of truth. You could drop and recreate the whole Postgres database from S3 without calling Strava again.

What you'd practice:
- creating an S3 bucket (with Block Public Access on)
- creating an IAM user whose policy only allows reading and writing that one bucket
- writing and reading files with Airflow's S3Hook (boto3 underneath)
- adding an AIRFLOW_CONN_AWS_DEFAULT connection in .env, the same way as subastas





Fair question. It looks like duplication, but the two copies do different jobs.

S3 is the storage, Postgres is the engine

- S3 only stores files. It's very cheap, practically unlimited, and very durable (AWS designs it to almost never lose a file). But it can't run a query, join tables or build silver.
- Postgres (or Snowflake, BigQuery, Redshift at bigger companies) runs SQL fast, and dbt needs it. But storage there costs much more and it's harder to manage at scale.

So companies use each one for what it's good at: S3 keeps everything forever, and the warehouse holds what's needed for queries right now.

Why keep the raw files in S3 too

1. Rebuilding from zero. If someone drops a table, a migration goes wrong, or you switch databases (Postgres to Snowflake, say), you reload from S3. Without S3 you'd have to call the API again, and APIs often don't give old data back: Strava has rate limits, and other APIs only keep the last 30 days.
2. Splitting extract from load. Fetching from the API and loading into the database become separate steps. If the load fails, you rerun only the load. The files are already in S3, so you don't call Strava again.
3. More than one reader. Lots of tools can read S3 files: Spark, Athena, DuckDB, a data science notebook, an ML pipeline. Raw data in S3 isn't tied to one database.
4. Cost at scale. At terabytes, keeping all the raw history only in the warehouse gets expensive. Companies often keep just the recent or useful part loaded and leave the full history in S3.
5. Proof of what arrived. The file is exactly what the source sent at that moment, which is handy for debugging ("did Strava send this, or did our code break it?") and for audits.

This pattern even has names: S3 is the data lake or landing zone, and the usual flow is called ELT (Extract → Load → Transform). dbt is the T.

For your project

Honestly, with a few MB of personal data you don't need any of this, and your Postgres bronze already covers point 1. Points 1 and 2 still apply on a small scale. The main reason is the one you gave: you'd be practicing the setup companies actually use, and that's a good reason for a portfolio project.

Want me to lay out the exact task changes next?