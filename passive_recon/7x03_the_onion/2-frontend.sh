#!/bin/bash
portal="http://portal.otono.example"
eol="http://eol-api.otono.internal"
deps_json=$(curl -s --max-time 10 "$portal/static/deps.json")

critical=""
outdated=""

while read -r name js api display; do
    real=$(curl -s --max-time 10 "$portal/static/js/$js" | head -c 400 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
    declared=$(echo "$deps_json" | jq -r --arg k "$name" '.[$k]')
    latest=$(curl -s --max-time 10 "$eol/$api.json" | jq -r '.[0].latest')
    [ "$real" != "$declared" ] && critical="$display/$real"
    older=$(printf '%s\n%s\n' "$real" "$latest" | sort -V | head -1)
    { [ "$real" != "$latest" ] && [ "$older" = "$real" ]; } && outdated="$name"
    sleep 0.2
done <<'TABLE'
jquery jquery.min.js jquery jQuery
vue vue.min.js vue Vue
bootstrap bootstrap.bundle.min.js bootstrap Bootstrap
lodash lodash.min.js lodash Lodash
axios axios.min.js axios axios
chart.js chart.min.js chart.js Chart.js
dompurify dompurify.min.js dompurify DOMPurify
moment moment.min.js moment moment
TABLE

echo "$critical"
echo "$outdated"
