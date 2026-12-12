#!/bin/bash
# M2 setup (docs/request-step.md section 7): the binaries from the request-step worktree, a clone of the tools checkout at the trial's base.
set -e
export TMPDIR=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp
export CANCHO_PACKAGES=/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/packages
C=/Users/alfonso/Workspace/alpibrusl/cancho-bin/cancho-d44389e2/bin/cancho
F=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-d2
M=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/m2run/w
rm -rf "$M"; mkdir -p "$M/workers" "$M/tools"
cd "$F"; . scripts/packages.sh
libs=$(ls src/*.cho | grep -v '/main\.cho$')
$C build src/*.cho --std -o "$M/forge"
$C build workers/repo_change.cho $libs --std -o "$M/workers/repo_change"
$C build workers/check_guard.cho $libs --std -o "$M/workers/check_guard"
$C build workers/repo_request.cho $libs spike/lib/dns.cho vendor/cancho-code/*.cho $PKG/http-client/*.cho $PKG/tls/*.cho $PKG/x509/*.cho --std -o "$M/workers/repo_request"
git clone -q /Users/alfonso/Workspace/alpibrusl/cancho-company/checkouts/tools "$M/ck"
git -C "$M/ck" checkout -q 86552ca
git -C "$M/ck" rev-parse HEAD
ls "$M/workers"
