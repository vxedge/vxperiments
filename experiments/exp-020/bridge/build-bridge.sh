#!/usr/bin/env bash
# Builds the KUKSA mw::com bridge of exp-020 from pinned sources, three times: as upstream wrote it,
# with 0001-sleep-when-no-data.patch, and with 0002-wait-for-the-receive-handler.patch. Also builds the S-CORE app it links against.
#
# Usage: build-bridge.sh WORK_DIR
# Leaves WORK_DIR/run (upstream), WORK_DIR/run-patched and WORK_DIR/run-receive, each holding databroker-mw-com, score-app
# and the configurations of this folder, ready for tools/bridge-campaign.sh.
# Needs git, curl, a Rust toolchain and a C++ compiler; Bazel is downloaded and checked here.
# Takes about 25 minutes on 16 cores and some 13 GB in WORK_DIR.
set -euo pipefail
W=$(mkdir -p "$1" && cd "$1" && pwd); here=$(cd "$(dirname "$0")" && pwd)
JOBS=${JOBS:-16}

DATABROKER=23914e2bb81fea9168aaad132c1895ba749cfb4a   # kuksa-databroker 0.7.2
PROTO=28bf76ae57085dad425eedd95bc7bd442e1314a7        # its proto submodule
INCUBATION=94a9952bbb723649ff10beb0350e420a5d144611   # kuksa-incubation, mw-com-provider of PR #40
COMMUNICATION=e4fba937dbd9882455b42da53c331221581138e2  # S-CORE communication v0.7.0, as S-CORE 1.0.0 pins
BASELIBS=dfbcb205b5846c63fc451c73576934118c26a9f5     # S-CORE baselibs v0.2.21
BAZEL=8.8.2
BAZEL_SHA256=bf463ba0f5f782e8fe31071bd2b821c2f6a27f03e5bb62f0879e88cbf3656e04  # its published .sha256

fetch() { # DIR URL COMMIT
  rm -rf "$1"; git init -q "$1"; git -C "$1" fetch -q --depth 1 "$2" "$3"; git -C "$1" checkout -q FETCH_HEAD
  test "$(git -C "$1" rev-parse HEAD)" = "$3"; rm -rf "$1/.git"; }

cd "$W"
fetch kuksa-databroker https://github.com/eclipse-kuksa/kuksa-databroker "$DATABROKER"
fetch kuksa-databroker/proto https://github.com/eclipse-kuksa/kuksa-proto "$PROTO"
fetch incubation https://github.com/eclipse-kuksa/kuksa-incubation "$INCUBATION"
cp -r incubation/mw-com-provider/. kuksa-databroker/; rm -rf incubation
fetch communication https://github.com/eclipse-score/communication "$COMMUNICATION"
fetch baselibs https://github.com/eclipse-score/baselibs "$BASELIBS"

# The S-CORE example the bridge's build expects, which no communication release contains.
mkdir -p communication/score/mw/com/example
cp -r "$here/vehicle-dynamics-example" communication/score/mw/com/example/

mkdir -p bin; b=bin/bazel-$BAZEL-linux-x86_64
[ -x "$b" ] || { curl -fsSL -o "$b" "https://github.com/bazelbuild/bazel/releases/download/$BAZEL/bazel-$BAZEL-linux-x86_64"
  echo "$BAZEL_SHA256  $b" | sha256sum -c --quiet; chmod +x "$b"; }
BZ=("$W/$b" --output_user_root="$W/bz")
(cd communication && "${BZ[@]}" build -c opt --jobs="$JOBS" //score/mw/com/example/vehicle-dynamics-example)
BB=$(cd communication && "${BZ[@]}" info -c opt bazel-bin 2>/dev/null)
export SCORE_COM_BAZEL_BIN=$BB SCORE_COM_LINK_PARAMS=$BB/score/mw/com/example/vehicle-dynamics-example/vehicle-dynamics-example-0.params
export CARGO_TARGET_DIR=$W/target

cd kuksa-databroker
grep -q '"databroker-mw-com"' Cargo.toml || sed -i '0,/members\s*=\s*\[/s//&\n  "mw_com_provider",\n  "databroker-mw-com",/' Cargo.toml
build() { # RUN_DIR
  cargo test -p mw_com_provider >"$W/test-$1.log" 2>&1; grep '^test result' "$W/test-$1.log"
  cargo build --release -p databroker-mw-com
  mkdir -p "$W/$1"; cp "$CARGO_TARGET_DIR/release/databroker-mw-com" "$W/$1/"
  cp "$BB/score/mw/com/example/vehicle-dynamics-example/vehicle-dynamics-example" "$W/$1/score-app"
  cp "$here"/{app.json,bridge.json,provider.json,clock.json,start-bridge.sh} "$W/$1/"; }
build run
patch -p1 < "$here/0001-sleep-when-no-data.patch"
build run-patched
patch -R -p1 < "$here/0001-sleep-when-no-data.patch"
patch -p1 < "$here/0002-wait-for-the-receive-handler.patch"
build run-receive
sha256sum "$W"/run*/databroker-mw-com "$W"/run*/score-app
