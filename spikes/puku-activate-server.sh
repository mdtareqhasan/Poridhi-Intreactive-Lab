#!/bin/sh
# "Activate Server" button target for the docker-basic profile.
# The inner dockerd can be down while the lab container is still up (it crashed or
# was OOM-killed); bring it back and wait until the API answers, so `docker run`
# works again without restarting the whole lab.
if docker info >/dev/null 2>&1; then
  echo "server already active"
  exit 0
fi

printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > /etc/resolv.conf 2>/dev/null || true
dockerd --storage-driver=vfs --dns=1.1.1.1 --dns=8.8.8.8 >/var/log/dockerd.log 2>&1 &

i=0
while [ "$i" -lt 30 ]; do
  if docker info >/dev/null 2>&1; then
    echo "server active"
    exit 0
  fi
  i=$((i + 1))
  sleep 1
done

echo "server failed to start — tail /var/log/dockerd.log" >&2
exit 1
