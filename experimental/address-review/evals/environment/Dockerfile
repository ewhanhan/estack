FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

# Trials have no package index, so everything they need is here. Harbor's agent installers use these packages.
RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates curl git procps ripgrep \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pytest==9.2.0

# The grader runs in a new container from this image, so the agent can't change the copy in /opt/original.
COPY history/ /tmp/history/
RUN bash /tmp/history/build.sh /workspace/orders \
    && mkdir -p /opt/original \
    && cp -R /workspace/orders /opt/original/orders \
    && rm -rf /tmp/history
