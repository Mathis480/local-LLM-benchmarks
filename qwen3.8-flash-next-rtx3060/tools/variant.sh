#!/bin/bash
# usage: variant.sh <label> [ENV=VAL ...]  -- runs bench with extra env in ondemand.env, then restores it
set -u
BK=~/.local/share/strata-backup; E=~/.config/strata/ondemand.env; L=$1; shift
cp $BK/config-strata/ondemand.env $E; for kv in "$@"; do echo "$kv" >> $E; done
systemctl --user stop strata-proxy.service strata-engine.service; sleep 2
export STRATA_API_KEY=$(python3 -I -c 'import json;print(json.load(open("$HOME/.config/strata/ondemand-iq3_s.json"))["api_key"])')
curl -s -m 600 -o /dev/null -H "Authorization: Bearer $STRATA_API_KEY" http://127.0.0.1:8080/v1/models
cd $BK && rm -rf bench-$L && ~/.local/bin/strata bench run --url http://127.0.0.1:8080 --credential-env STRATA_API_KEY --suite standard-v1 --out bench-$L --output human > bench-$L.log 2>&1
cp $BK/config-strata/ondemand.env $E
echo "== $L ($*)"; grep -E '^\s+(short|prompt-4k|prompt-16k) ' bench-$L.log
