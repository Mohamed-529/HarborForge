FROM node:20-slim@sha256:32e8a161717b98f70022a9280005c38a20233022105c0251449203095611a084

RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN git init /app \
    && git -C /app remote add origin https://github.com/colinhacks/zod.git \
    && git -C /app fetch --depth 1 origin e30870369d5b8f31ff4d0130d4439fd997deb523 \
    && git -C /app checkout --detach FETCH_HEAD \
    && rm -rf /app/.git \
    && npm ci --ignore-scripts
