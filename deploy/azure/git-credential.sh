#!/bin/sh
# git's credential helper: the token from the container's secret, and only for
# the host the estate is on. It is in no file and on no command line.
[ "$1" = get ] || exit 0
host=
while IFS='=' read -r key value; do
  [ "$key" = host ] && host=$value
done
wanted=$(printf '%s' "$ESTATE_REPOSITORY" | sed -E 's#^https://([^/@]*@)?([^/]+)/.*#\2#')
if [ -n "$GIT_TOKEN" ] && [ "$host" = "$wanted" ]; then
  echo "username=terrane"
  echo "password=$GIT_TOKEN"
fi
