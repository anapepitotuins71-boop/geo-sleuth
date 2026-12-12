#!/bin/bash
# usage: fetch.sh Title outname
curl -s -m 40 "https://en.wikipedia.org/w/index.php?title=$1&action=raw" > "$2.txt"; echo "$2 $(wc -c < $2.txt) $(head -c 60 $2.txt | tr '\n' ' ')"
