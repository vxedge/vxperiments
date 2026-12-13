#!/bin/sh
# Starts the S-CORE app (with the argument "app"), then the databroker with its mw::com provider.
if [ "$1" = app ]; then /r/score-app /r/app.json 100 60 >/tmp/app.log 2>&1 & sleep 1; fi
exec /r/databroker-mw-com --address 0.0.0.0:55555 --provider-config /r/provider.json --score-config /r/bridge.json
