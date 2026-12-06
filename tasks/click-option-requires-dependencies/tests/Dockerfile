FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Shared cached verifier tooling layer across all generated Click tasks
RUN pip install --no-cache-dir \
        flit-core==3.12.0 \
        pytest==8.4.1 \
        pytest-json-ctrf==0.3.5

WORKDIR /app

# Prepare clean pinned baseline (8.5.1); Harbor copies the agent's collected
# /app/src/click artifact over this directory prior to executing /tests/test.sh.
RUN git init /app \
    && git -C /app remote add origin https://github.com/pallets/click.git \
    && git -C /app fetch --depth 1 origin cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && git -C /app checkout --detach FETCH_HEAD \
    && rm -rf /app/.git \
    && mkdir -p /app/src/click /logs/verifier \
    && pip install --no-cache-dir --no-build-isolation --no-deps -e /app

COPY . /tests/
RUN chmod +x /tests/test.sh /tests/grade.py
