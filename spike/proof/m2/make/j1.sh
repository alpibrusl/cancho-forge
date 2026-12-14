#!/bin/sh
# judge one tree: j1.sh <name> <proof>
M=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch; J=$M/m2p; [ -s $J/mlog/$1.rc ] && exit 0
g=${2%/*}; i=${2#*/}; mkdir -p $J/mtools/$1
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges --memory 6g --user "$(id -u)" -e HOME=/tmp -v "$J/mut/$1:/src:ro" -v "$J/mtools/$1:/out" -v "$J/jin.sh:/jin.sh:ro" -v "$M/$g/found/${i%-*}/${i#*-}.patch:/proof.patch:ro" cancho-tools-suite:0.1.1 timeout 900 sh /jin.sh > $J/mlog/$1.log 2>&1 < /dev/null
echo $? > $J/mlog/$1.rc
