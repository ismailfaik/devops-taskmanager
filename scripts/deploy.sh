#!/bin/bash

set -euo pipefail

TAG="${1:-${SSH_ORIGINAL_COMMAND:-}}"

if [[ ! "$TAG" =~ ^[0-9a-f]{40}$ ]]; then
    echo "Invalid Git commit SHA"
    exit 1
fi

cd /home/safae/projet_devops/devops-taskmanager/docker

export APP_IMAGE_TAG="$TAG"

echo "Deploying version: $TAG"

docker compose pull app

docker compose up -d --no-build --no-deps app

echo "Checking application health..."

for i in {1..30}; do
    if curl -fsS --max-time 3 \
        http://localhost:5000/health; then

        if grep -q '^APP_IMAGE_TAG=' .env; then
            sed -i "s/^APP_IMAGE_TAG=.*/APP_IMAGE_TAG=$TAG/" .env
        else
            printf '\nAPP_IMAGE_TAG=%s\n' "$TAG" >> .env
        fi

        echo "Deployment successful"
        exit 0
    fi

    sleep 5
done

echo "Deployment failed: application unhealthy"
exit 1
