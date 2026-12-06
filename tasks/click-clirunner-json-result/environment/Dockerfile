FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates patch \
    && rm -rf /var/lib/apt/lists/*

# Shared cached tooling layer across all generated Click tasks
RUN pip install --no-cache-dir flit-core==3.12.0 pytest==8.4.1

WORKDIR /app

# Zero-leakage pinned release baseline (8.5.1): fetch ONLY the verified
# starting commit, purge git history & remotes, then initialize a clean 1-commit workspace.
RUN git init /app \
    && git -C /app remote add origin https://github.com/pallets/click.git \
    && git -C /app fetch --depth 1 origin cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && git -C /app checkout --detach FETCH_HEAD \
    && rm -rf /app/.git \
    && git -C /app init -b main \
    && git -C /app config user.email "agent@harbor.local" \
    && git -C /app config user.name "Harbor Agent" \
    && git -C /app add -A \
    && git -C /app commit -q -m "Baseline workspace snapshot (8.5.1)" \
    && git config --system --add safe.directory '*' \
    && pip install --no-cache-dir --no-build-isolation --no-deps -e /app

# Non-root agent user (satisfies Harbor v0.25.0 `root-agent` security lint rule)
RUN useradd -m -s /bin/bash agent \
    && chown -R agent:agent /app
