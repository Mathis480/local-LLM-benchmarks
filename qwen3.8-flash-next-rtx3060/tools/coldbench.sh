#!/usr/bin/env bash
# Cold Strata benchmark with telemetry: stop engine, wake it, run the standard suite, log CPU/GPU.
# Usage: coldbench.sh <label>   -> result folder in ~/bench-results, telemetry + console log copied into it.
label=${1:?usage: coldbench.sh <label>}
here=$(dirname "$(readlink -f "$0")")
cfg=$(sed -n 's/^STRATA_CONFIG=//p' ~/.config/strata/ondemand.env)
export STRATA_API_KEY=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['api_key'])" "$cfg") || exit 1
systemctl --user stop strata-proxy.service strata-engine.service; sleep 3
for i in $(seq 1 60); do
  curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $STRATA_API_KEY" http://127.0.0.1:8080/v1/models | grep -q 200 && break
  sleep 5
done
tmp=$(mktemp -d)
"$here/telemetry.sh" "$tmp/telemetry.csv" & mon=$!
cd ~ && strata bench run --url http://127.0.0.1:8080 --credential-env STRATA_API_KEY > "$tmp/bench.log" 2>&1
kill $mon
res=$(sed -n 's/^Report: \(.*\)\/README.md$/\1/p' "$tmp/bench.log")
[ -d "$res" ] || { echo "no result folder, log in $tmp" >&2; exit 1; }
cp "$tmp/telemetry.csv" "$tmp/bench.log" "$res/"; echo "$label" > "$res/label.txt"
grep -E "^(Status|  short|  prompt|Sanity)" "$tmp/bench.log"
LC_ALL=C awk -F, 'NR>1 && $7>20 {n++; tc+=$2; if($2>mt)mt=$2; b+=$3; m+=$4; gt+=$6; gw+=$7}
  END{printf "under load (%d samples): CPU Tctl avg %.1f max %.1f, CPU busy avg %.0f %%, CPU clock avg %.0f MHz, GPU avg %.0f C %.0f W\n",n,tc/n,mt,b/n,m/n,gt/n,gw/n}' "$res/telemetry.csv"
echo "saved: $res"
