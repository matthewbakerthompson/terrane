#!/bin/sh
# Fetch the estate and serve it. Every setting comes from the environment,
# which main.bicep fills in.
set -eu

: "${ESTATE_REPOSITORY:?the https address of the repository holding the estate}"
: "${PUBLIC_URL:?the address this server is reached at}"
: "${TENANT_ID:?the Entra tenant whose people may call}"
: "${AUDIENCES:?what a token must be for, separated by spaces}"
case "$ESTATE_REPOSITORY" in
  https://*) ;;
  *) echo "ESTATE_REPOSITORY is an https address" >&2; exit 2 ;;
esac

git config --global credential.helper /usr/local/bin/git-credential.sh
git config --global credential.useHttpPath false
git config --global user.name "${COMMIT_NAME:-Terrane}"
git config --global user.email "${COMMIT_EMAIL:-terrane@localhost}"
export GIT_TERMINAL_PROMPT=0
# gh reads its own variable, and is used only for an estate on GitHub.
[ "${SUBMIT:-none}" = github ] && export GH_TOKEN="$GIT_TOKEN"

estate="$HOME/estate"
if [ ! -d "$estate/.git" ]; then
  git clone --quiet --depth 1 -- "$ESTATE_REPOSITORY" "$estate"
fi

set -- --host 0.0.0.0 --port 8080 --public-url "$PUBLIC_URL" --tenant "$TENANT_ID" --scope "${SCOPE:-access_as_user}" \
  --submit "${SUBMIT:-none}" --pull "${PULL_MINUTES:-5}" --out /data
for audience in $AUDIENCES; do
  set -- "$@" --audience "$audience"
done
# Only behind the platform's sign-in, which sets the header and takes a
# caller's own away; main.bicep turns it on once that is there.
case "${CANVAS:-false}" in
  [Tt]rue) set -- "$@" --user-header X-MS-CLIENT-PRINCIPAL-NAME ;;
esac
exec terrane --root "$estate/${ESTATE_FOLDER:-.}" mcp "$@"
