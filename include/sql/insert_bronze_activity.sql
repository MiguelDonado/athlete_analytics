INSERT INTO bronze.activity (activity_id, payload)
VALUES (%(activity_id)s, %(payload)s)
ON CONFLICT DO NOTHING
