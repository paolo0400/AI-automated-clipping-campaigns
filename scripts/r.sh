#!/bin/sh
# Read small windows of a clipper transcript.txt instead of the whole file (saves usage).
#   sh r.sh transcript.txt 40 60 120 135     -> sentences [40]..[60] and [120]..[135]
f=$1; shift; while [ $# -gt 1 ]; do awk -v a=$1 -v b=$2 'substr($0,1,1)=="["{n=substr($0,2,index($0,"]")-2)+0; if(n>=a&&n<=b) print substr($0,1,170)}' $f; echo ----; shift 2; done
