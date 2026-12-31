#!/bin/sh
# All tests, in the built-in emulators (no ROMs needed). Needs a C compiler.
#   test/run.sh       both versions      test/run.sh 2e | gs   only one
cd "$(dirname "$0")"; e=0; mkdir -p out
cc -O2 -shared -fPIC -o cpu.so cpu.c && cc -O2 -shared -fPIC -o cpu816.so cpu816.c || exit 1
t() { v=$1; n=$2; shift 2
  if python3 $n.py "$@" > out_$n.txt 2>&1; then echo "$v $n: $(tail -1 out_$n.txt)"; rm -f out_$n.txt; else echo "$v $n: FAILED, see test/out_$n.txt"; e=1; mv out_$n.txt out_$n$v.txt; fi; }
if [ "$1" != gs ]; then
  for n in tplay tseek tnext tstur tstop tend tlimit tff tdaniel tcards tinput tnet tcogs thang tsrv tdz tcol tnames tbig tmisc tvirt tsplash; do t 2e $n; done
  t 2e tbig2 cogs
  t 2e tdisk ../disk/CDIIE_140K.po ../disk/CDIIE_800K.po
fi
if [ "$1" != 2e ]; then
  export GS=1
  for n in tplay tseek tnext tstur tstop tend tlimit tff tdaniel tcards tnet tcogs thang tsrv tdz tnames tbig tmisc tvirt tsplash tgs; do t gs $n; done
  t gs tbig2 cogs
  t gs tdisk ../disk/CDIIGS_800K.po
  t gs tsound
fi
exit $e
