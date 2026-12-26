# Terrane for an organization's own Azure: the catalog's tools for assistants
# and the canvas for the people they answer. README.md beside this file has
# the steps.
FROM python:3.13-slim

# git fetches the estate and sends proposals; chromium draws the pictures and
# a diagram's text; gh is for an estate on GitHub.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git chromium gh fonts-liberation \
 && rm -rf /var/lib/apt/lists/*

# A wheel put in wheels/ is installed instead of PyPI's, for a build of your
# own. By its file: pip takes PyPI's when the two have one version.
COPY wheels/ /wheels/
ARG TERRANE_VERSION=">=1.6"
RUN wheel=$(ls /wheels/terrane-*.whl 2>/dev/null | tail -n 1) \
 && if [ -n "$wheel" ]; then pip install --no-cache-dir "${wheel}[mcp,yaml]"; \
    else pip install --no-cache-dir "terrane[mcp,yaml]${TERRANE_VERSION}"; fi

COPY start.sh git-credential.sh /usr/local/bin/
RUN sed -i 's/\r$//' /usr/local/bin/start.sh /usr/local/bin/git-credential.sh \
 && chmod 755 /usr/local/bin/start.sh /usr/local/bin/git-credential.sh \
 && useradd --create-home --uid 10001 terrane \
 && install -d -o terrane /data

ENV TERRANE_CHROME=/usr/bin/chromium PYTHONUNBUFFERED=1
USER terrane
EXPOSE 8080
CMD ["/usr/local/bin/start.sh"]
