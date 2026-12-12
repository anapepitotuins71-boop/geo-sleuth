#!/bin/bash
cd /tmp/w
for p in "$@"; do
 fn=$(echo "$p" | tr ' /()' '____')
 curl -s -m 30 -o "$fn.w" --get --data-urlencode "title=$p" --data-urlencode "action=raw" "https://en.wikipedia.org/w/index.php"
 echo "$p $(wc -c <$fn.w) $(head -c 12 $fn.w | tr -d '\n')"
done
