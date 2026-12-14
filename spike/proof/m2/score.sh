#!/bin/sh
# M2's figures against its rule (docs/acceptance-proof.md section 6), from results.tsv and judged.tsv. Usage: score.sh <out dir>
# A pull request and a live patch with the same tools count once each, as the rule says "every pull request and every kept patch".
awk -F'\t' '
FNR==1{f++}
f==1 && FNR>1{n++; usd+=$5; if($2=="ok"){ok++; if($7==0) use++; else cannot++} else ref=ref" #"$1":"$2}
f==2 && $6~/^odd/{odd++}
f==2 && $3!="incomplete" && $6!="none"{j++; if($6==$4) agree++; else dis=dis" #"$1"/"$2"(finder "$4", proof "$6")"
  if($4=="fail"){wrong++; if($6=="pass"){ if($5=="red") passred=passred" "$2; else passgreen=passgreen" "$2 }}}
f==2 && $3=="incomplete"{all++; if($6!="none"){i++; if($6=="fail") caught++; else miss=miss" "$2}}
END{
  printf "proofs written            %d of %d issues (%d more have a line they cannot say)%s\n", use, n, cannot, ref
  printf "  rule: at least 15 of 19                               %s\n", (use>=15?"met":"NOT MET")
  printf "agreement with the finder %d of %d changes = %.1f%%%s\n", agree, j, j?100*agree/j:0, dis
  printf "  rule: at least 90%%                                    %s\n", (j&&agree/j>=0.9?"met":"NOT MET")
  printf "wrong changes passed      of %d: suite green:%s; suite red:%s\n", wrong, passgreen?passgreen:" none", passred?passred:" none"
  printf "  rule as fixed: none                                   %s\n", passgreen||passred?"NOT MET":"met"
  printf "  rule as proposed: none that the suite passes          %s\n", passgreen?"NOT MET":"met"
  printf "incomplete fixes failed   %d of %d judged (%d in the set) = %.1f%%%s\n", caught, i, all, i?100*caught/i:0, miss
  printf "  rule: at least 90%%, 20 in the set                    %s\n", (all<20?"NOT MEASURED":(i&&caught/i>=0.9?"met":"NOT MET"))
  printf "spent                     $%.4f, $%.4f a proof; odd endings %d\n", usd, n?usd/n:0, odd
}' "$1/results.tsv" "$1/judged.tsv"
