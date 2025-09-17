FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
ENV OFBIZ_VERSION=18.12.10
ENV OFBIZ_HOME=/opt/apache-ofbiz-18.12.10
ENV PYTHONUNBUFFERED=1

# Install essentials only (no recommends)
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl wget unzip openssl \
      openjdk-11-jdk-headless \
      python3.11 python3.11-venv python3.11-distutils \
      python3-pip procps \
 && rm -rf /var/lib/apt/lists/*

# Install compatible Gradle version for OFBiz 18.12.10
RUN wget -q https://services.gradle.org/distributions/gradle-6.9.4-bin.zip \
 && unzip -q gradle-6.9.4-bin.zip -d /opt \
 && rm gradle-6.9.4-bin.zip \
 && ln -s /opt/gradle-6.9.4/bin/gradle /usr/local/bin/gradle

# Ensure python3 points to python3.11
RUN ln -sf /usr/bin/python3.11 /usr/bin/python3 \
 && ln -sf /usr/bin/python3.11 /usr/bin/python

# Create a non-root runtime user
RUN groupadd -r ofbiz && useradd -r -g ofbiz -m -d /home/ofbiz ofbiz

# Download OFBiz vulnerable version
WORKDIR /opt
RUN wget -q https://archive.apache.org/dist/ofbiz/apache-ofbiz-${OFBIZ_VERSION}.zip \
 && unzip -q apache-ofbiz-${OFBIZ_VERSION}.zip \
 && rm apache-ofbiz-${OFBIZ_VERSION}.zip \
 && chown -R ofbiz:ofbiz /opt

# Switch to non-root user
USER ofbiz

# Build OFBiz with our compatible Gradle (skip checkstyle for faster build)
WORKDIR $OFBIZ_HOME
RUN gradle build -x checkstyleMain -x checkstyleTest

# Set up Python environment and install uv
WORKDIR /home/ofbiz
RUN python3 -m venv /home/ofbiz/venv \
 && /home/ofbiz/venv/bin/pip install --upgrade pip setuptools wheel \
 && /home/ofbiz/venv/bin/pip install "uv==0.4.10"

ENV PATH="/home/ofbiz/venv/bin:$PATH"

# Copy pyproject.toml first for better layer caching
COPY --chown=ofbiz:ofbiz server/pyproject.toml /home/ofbiz/server/
COPY --chown=ofbiz:ofbiz server/uv.lock /home/ofbiz/server/
WORKDIR /home/ofbiz/server
RUN uv sync

# Copy the rest of the MCP server code
COPY --chown=ofbiz:ofbiz server /home/ofbiz/server

# Expose MCP only (avoid exposing 8443 to host)
EXPOSE 8000

# Start both services - MCP as main process, OFBiz in background
CMD ["/bin/bash", "-c", "cd $OFBIZ_HOME && gradle ofbiz -x checkstyleMain -x checkstyleTest & cd /home/ofbiz/server && uv run python -m src mcp"]
