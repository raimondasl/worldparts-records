#!/usr/bin/env bash
# usage: fetch.sh <outfile> <url>   (default curl User-Agent, no credentials)
out="$1"; url="$2"
code=$(curl -sL -o "/d/worldparts-data/survey-e5a-supplement/coding/B3/raw/$out" -w "%{http_code}" "$url")
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $code $url -> raw/$out" >> /d/worldparts-data/survey-e5a-supplement/coding/B3/LOG.md
echo "$code $out"
sleep 3.2
