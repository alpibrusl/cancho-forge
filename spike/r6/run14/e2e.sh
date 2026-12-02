set -u; d=$1; patch=$2; H=$3; E=$4; P=$5
t=$d/e2e-tree; h=$d/hand2; rm -rf $t $h; cp -R $d/checkout $t; cp -R $d/checkout $h
[ "$patch" = - ] || (cd $t && patch -p1 -s -i $patch) || echo "patch fails"
(cd $h && patch -p1 -s -i $H); for f in $E; do mkdir -p $t/$(dirname $f); cp $h/$f $t/$f; done
(cd $t && $CANCHO build) > $d/e2e-build.out 2>&1 || { echo "build failed"; exit; }
(cd $t && $CANCHO test) > $d/e2e-test.out 2>&1 && echo "its own tests pass" || echo "its own tests FAIL"
for f in $E; do (cd $t && $P/script-test.sh gateway $f) 2>&1 | tail -4; done
