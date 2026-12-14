#!/bin/sh
cd /Users/alfonso/Workspace/alpibrusl/cancho-bin/scratch/m2p; cut -f1,2 mut.tsv | xargs -P 4 -n 2 sh j1.sh; echo "judged $(ls mlog/*.rc | wc -l)"
