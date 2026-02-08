#!/bin/bash
# MinIO bucket creation script for AegisFlow

# Wait for MinIO to be ready
echo "Waiting for MinIO to start..."
sleep 10

# Configure MinIO client
mc alias set local http://minio:9000 minioadmin minioadmin

# Create buckets
echo "Creating MinIO buckets..."

# Raw tickets storage
mc mb local/tickets-raw --ignore-existing
echo "Created bucket: tickets-raw"

# Processed tickets storage
mc mb local/tickets-processed --ignore-existing
echo "Created bucket: tickets-processed"

# Finance data storage
mc mb local/finance-data --ignore-existing
echo "Created bucket: finance-data"

# Logs storage
mc mb local/logs --ignore-existing
echo "Created bucket: logs"

# Models storage for AI models
mc mb local/models --ignore-existing
echo "Created bucket: models"

# Digests and reports
mc mb local/digests --ignore-existing
echo "Created bucket: digests"

# Backups
mc mb local/backups --ignore-existing
echo "Created bucket: backups"

# Set bucket policies (read-write for internal use)
mc policy set public local/tickets-raw
mc policy set public local/tickets-processed
mc policy set public local/finance-data
mc policy set public local/logs
mc policy set public local/models
mc policy set public local/digests
mc policy set public local/backups

# Create folder structure
mc cp /dev/null local/tickets-raw/.gitkeep
mc cp /dev/null local/tickets-processed/.gitkeep
mc cp /dev/null local/finance-data/.gitkeep
mc cp /dev/null local/logs/.gitkeep
mc cp /dev/null local/models/.gitkeep
mc cp /dev/null local/digests/.gitkeep
mc cp /dev/null local/backups/.gitkeep

echo "MinIO buckets created successfully!"
echo "Available buckets:"
mc ls local/

# List all buckets
echo "Bucket listing:"
mc ls local/
