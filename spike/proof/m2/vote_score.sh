#!/bin/sh
# The vote's figures against its rule (docs/acceptance-proof.md section 6.1). Usage: vote_score.sh <set 1|2> <trees.tsv> <run dir> <run dir> <run dir>
set -u
d=$(dirname "$0"); s=$1; t=$2; shift 2
[ $# = 3 ] || { echo "vote_score.sh: three runs, not $#" >&2; exit 2; }
sh "$d/vote.sh" "$t" "$@" | awk -F'\t' -v s="$s" '
function say(ok){return ok?"met":"NOT MET"}
FILENAME!="-"{if(FNR>1){seen[$1]=1; usd+=$5; if($2=="ok"&&$7==0)u[$1]++}; next}
$3!="incomplete"{n++; if($8!="unsettled"){j++; if($8==$4)a++; else dis=dis" #"$1"/"$2"(finder "$4", "$6" to "$7")"}
  if($4=="fail"){w++; if($8=="fail")wf++; if($8=="pass"&&!(s==1&&$1==93))wp=wp" "$2}; if($4=="pass"&&$8=="pass")rp++}
$3=="incomplete"{all++; if($8!="unsettled"){i++; if($8=="fail")c++; else miss=miss" "$2}}
END{
  for(x in seen){issues++; if(u[x]>=2)dec++}
  need=s==1?15:12; pmin=s==1?30:10; imin=s==1?15:8; wmin=s==1?4:1
  printf "issues with two usable proofs    %d of %d; at least %d: %s\n", dec, issues, need, say(dec>=need)
  printf "changes the vote settles         %d of %d; at least %d: %s\n", j, n, pmin, say(j>=pmin)
  printf "agreement with the finder        %d of %d = %.1f%%; at least 90%%: %s%s\n", a, j, j?100*a/j:0, say(j&&a/j>=0.9), dis
  printf "wrong changes passed             none:%s%s; failed by the vote %d of %d, at least %d: %s\n", wp?" NOT MET":" met", wp, wf, w, wmin, say(wf>=wmin)
  printf "incomplete fixes failed          %d of %d settled (%d in the set); at least %d settled and 90%% failed: %s%s\n", c, i, all, imin, say(i>=imin&&c/i>=0.9), miss
  printf "right changes passed (no rule)   %d\n", rp
  printf "spent                            $%.4f, $%.4f an issue\n", usd, issues?usd/issues:0
  ok=dec>=need&&j>=pmin&&a/j>=0.9&&!wp&&wf>=wmin&&i>=imin&&c/i>=0.9
  print "the whole rule: " say(ok); exit !ok}' "$1/results.tsv" "$2/results.tsv" "$3/results.tsv" -
