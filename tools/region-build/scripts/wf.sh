#!/bin/bash
# usage: wf.sh Title ... ; saves /tmp/w/<Title>.txt
cd /tmp
for t in "$@"; do
  curl -s -m 40 -A "orbis-terrae-pack-builder/1.0" "https://en.wikipedia.org/w/index.php?title=$t&action=raw" -o "w/$t.txt"
  echo "$t $(wc -c < "w/$t.txt") $(head -c 70 "w/$t.txt" | tr '\n' ' ')"
  sleep 5
done
