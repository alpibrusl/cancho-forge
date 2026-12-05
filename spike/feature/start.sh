#!/bin/sh
# Makes a run directory for a feature of a product from the product's own folder (docs/product-folder.md, section 4):
# <product checkout>/forge/features/<feature>/ holds flow.tsv, roles/ and in/. The directories the stages write into are made
# here, because the tools' `write` makes a file and a stage cannot make a directory (section 38 of the feature pipeline).
# A measurement's tool; no part of Forge.  Usage: start.sh <product checkout, absolute> <feature> <run dir, absolute, not there yet>
set -eu
product=$1; feature=$2; run=$3
case $feature in *[!a-z0-9-]*|"") echo "not a feature's name: $feature"; exit 2 ;; esac
from=$product/forge/features/$feature
[ -f "$from/flow.tsv" ] && [ -d "$from/roles" ] || { echo "$from has no flow.tsv and roles/"; exit 2; }
[ ! -e "$run" ] || { echo "$run is there already"; exit 2; }
mkdir -p "$run/set" "$run/spec" "$run/stub/src" "$run/stub/tests"
cp "$from/flow.tsv" "$run/"; cp -R "$from/roles" "$run/"
if [ -d "$from/in" ]; then cp -R "$from/in" "$run/"; fi
echo "made $run from $from"
