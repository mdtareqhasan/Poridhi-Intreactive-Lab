#!/bin/sh
# puku docker-basic entrypoint: start the inner dockerd (vfs storage works nested
# under overlay2 hosts), wait until it answers, then exec the container command
# (sleep infinity keeps the lab container alive; shells come in via docker exec).
set -e
# The outer embedded resolver (127.0.0.11) answers "server misbehaving" from
# inside DinD (inner/outer embedded DNS share one netns) — point the daemon's
# own lookups (image pulls) at public resolvers when they are reachable
# (native Linux with egress); otherwise keep the generated resolv.conf.
if nslookup registry-1.docker.io 1.1.1.1 >/dev/null 2>&1; then
  printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf
fi
dockerd --storage-driver=vfs --dns=1.1.1.1 --dns=8.8.8.8 > /var/log/dockerd.log 2>&1 &
i=0
while [ $i -lt 60 ]; do
  if docker info >/dev/null 2>&1; then
    break
  fi
  i=$((i + 1))
  sleep 1
done
exec "$@"
