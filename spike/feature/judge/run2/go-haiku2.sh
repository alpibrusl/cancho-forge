export TMPDIR=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp
export STAGE_TOOL_AGENT=cancho STAGE_ASK_STAGES=
export STAGE_BIN=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/agent-stage/build/stage STAGE_TOOLS_MCP=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tools-stage/build/mcp STAGE_RUN_MCP=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tools-stage/build/mcp-run
export STAGE_CHECKOUT=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/judge-checkout STAGE_KEY=/Users/alfonso/Workspace/alpibrusl/cancho-company/keys/anthropic.key
export STAGE_MODEL=claude-haiku-5-5 STAGE_PRICES=100,500,125,10 STAGE_STEPS=80 STAGE_BUDGET=0.04 STAGE_THINKING=disabled
for set_ in webcam2 webcam3 markers; do
  mkdir -p /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/judge-runs/h2-proofs/$set_
  case $set_ in webcam2) cut=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-prtext/spike/feature/webcam2/run1/build/cut.tsv;; webcam3) cut=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-prtext/spike/feature/webcam3/run1/stages/cut.tsv;; markers) cut=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-prtext/spike/feature/markers/in/cut.tsv;; esac
  cut -f1,3 $cut | while read step mod; do
    run=/Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/judge-runs/h2-$set_-$step
    sh /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-prtext/spike/feature/judge/start.sh $run $set_ $step
    sh /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-prtext/spike/feature/stages.sh /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/tmp/becausebin/forge $run "sh /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/judge-runs/one-start.sh /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/forge-prtext/spike/feature/agent-by-stage.sh" > $run.out 2>&1
    p=$run/set/proofs/${mod}_proof${step}_test.cho
    fns=$(grep -c -E '^(pub )?fn ' $run/spec/$step.md); n=0; [ -f $p ] && n=$(grep -c 'test.assert' $p)
    spent=$(grep -h '^{' $run/logs/*.log | sed 's/.*"total_cost_usd": \([0-9.]*\).*/\1/' | paste -sd+ - | bc)
    if [ -f $p ] && [ $n -ge $((40 * fns)) ]; then v=done; cp $p /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/judge-runs/h2-proofs/$set_/; else v=not-done; fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' $set_ $step $fns $n $v "$spent"
  done
done
