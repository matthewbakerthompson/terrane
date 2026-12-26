# A team server: `terrane serve`, for whoever runs it. docs/TEAM-SERVER.md says
# what it needs around it, a sign-in in front of it first of all.
#
#     docker build --build-arg TERRANE_VERSION=<a release> -t terrane-serve .
#
# Nothing is copied from the folder this is built in: the package comes from
# PyPI, at the release the build names.

# To pull from a registry of your own, or for a base that carries your pip
# settings and certificates.
ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE}

# The certificates are only a recommendation of git's, and without them no
# https address can be cloned.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# No default, so that a build says which release it is. The last line fails
# the build, and not the first start, on a release from before `serve`.
ARG TERRANE_VERSION
RUN pip install --no-cache-dir "terrane==${TERRANE_VERSION:?name a release with --build-arg TERRANE_VERSION=}" \
    && terrane serve --help > /dev/null

# By number, so that a platform told to refuse root can see that it is not.
RUN useradd --uid 10001 --create-home terrane
USER 10001
WORKDIR /home/terrane

# Without this the lines that say it started wait in a buffer, out of the log.
ENV PYTHONUNBUFFERED=1

EXPOSE 8020

# Nothing answers until the repository is cloned, which is given ten minutes,
# and the model is loaded; the first answer ends the start period. No proxy:
# with HTTP_PROXY set for git, the question went to it and not to the server.
HEALTHCHECK --start-period=720s --interval=30s --timeout=5s \
    CMD ["python", "-c", "from urllib.request import ProxyHandler, build_opener; build_opener(ProxyHandler({})).open('http://127.0.0.1:8020/healthz', timeout=4)"]

# As process 1 Python is not stopped by the usual SIGTERM, and was killed ten
# seconds later.
STOPSIGNAL SIGINT

ENTRYPOINT ["terrane", "serve"]
