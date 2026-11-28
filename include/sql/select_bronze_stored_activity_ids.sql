SELECT activity_id
FROM bronze.activity
WHERE activity_id = ANY(%(activity_ids)s)
