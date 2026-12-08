#!/bin/bash
# usage: [STEPS="speed longctx quality"] [TARGETS=128000,250000] run_model.sh <profile.json> <label>
# Cold start of one model via the on-demand service, then: speed bench, long context, quality round.
set -u
P=$1; L=$2; STEPS=${STEPS:-speed longctx quality}; TARGETS=${TARGETS:-128000,250000}
D=$(cd "$(dirname "$0")/.." && pwd); R=$D/runs; E=~/.config/strata/ondemand.env
cp $E $E.before-$L || exit 1
echo "STRATA_CONFIG=$P" > $E
systemctl --user stop strata-proxy.service strata-engine.service
# wait until the previous engine has really released the card (cold start, full VRAM for the new one)
for i in $(seq 120); do [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)" -lt 1500 ] && break; sleep 1; done
echo "VRAM belegt vor Start: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
systemctl --user start strata-proxy.socket
export STRATA_API_KEY=$(python3 -I -c 'import json,sys;print(json.load(open(sys.argv[1]))["api_key"])' "$P") || exit 1
echo "== $L: kalt starten $(date +%T)"
curl -s -m 900 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $STRATA_API_KEY" http://127.0.0.1:8080/v1/models
systemctl --user is-active --quiet strata-engine || { echo "FEHLER: Engine $L nicht gestartet"; journalctl --user -u strata-engine -n 15 --no-pager | cut -c1-250; exit 1; }
if [[ " $STEPS " == *" speed "* ]]; then
echo "== $L: speed $(date +%T)"
rm -rf $R/speed-$L
~/.local/bin/strata bench run --url http://127.0.0.1:8080 --credential-env STRATA_API_KEY --suite standard-v1 --out $R/speed-$L --output human > $R/speed-$L.log 2>&1
grep -E 'tok/s|passed|failed' $R/speed-$L.log | tail -12
fi
if [[ " $STEPS " == *" longctx "* ]]; then
  echo "== $L: longctx $(date +%T)"
  rm -rf $R/longctx-$L
  python3 -I $D/tools/longctx.py --url http://127.0.0.1:8080 --model default --out $R/longctx-$L --targets $TARGETS --depths 10,50,90 > $R/longctx-$L.log 2>&1
  tail -6 $R/longctx-$L.log | cut -c1-220
fi
if [[ " $STEPS " == *" quality "* ]]; then
echo "== $L: quality $(date +%T)"
python3 -I $D/run_quality.py --label $L --out $R/quality-$L --repeat 2 > $R/quality-$L.log 2>&1
grep -c ' OK ' $R/quality-$L.log
fi
echo "== $L: fertig $(date +%T)"
