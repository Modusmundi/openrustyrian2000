#!/bin/bash
# usage: compare.sh  -- summarise out/ (determinism, per-demo fork vs ref, user files)
cd "$(dirname "$0")/out"
first_diff() { # file-a file-b -> first differing line number or "none"
	cmp -s "$1" "$2" && { echo none; return; }
	diff <(cat -n "$1") <(cat -n "$2") | awk '/^[<>]/{print $2; exit}'
}
cmpl() { # a b same-word -> "offset(1-based) octal-a octal-b;..." or same-word
	local r; r=$(cmp -l "$1" "$2" | tr -s ' ' | tr '\n' ';'); echo "${r:-$3}"
}
echo "## determinism"
for p in fork-demos ref-demos fork-noseed; do
	printf '%-12s a vs b: %s\n' "$p" "$(cmp -s $p-a/state.txt $p-b/state.txt && echo identical || echo DIFFERENT)"
done
echo "## per demo, fork vs ref"
for n in 1 2 3 4 5; do
	for s in fork-demos ref-demos fork-noseed; do
		awk -v n=$n '/^DEMO /{d=$2} /^HALT/{d=0} d==n' $s-a/state.txt > /tmp/t2kval-cmp-$s-$n.txt
	done
	fr=$(first_diff /tmp/t2kval-cmp-fork-demos-$n.txt /tmp/t2kval-cmp-ref-demos-$n.txt)
	frames=$(grep -c '^F ' /tmp/t2kval-cmp-fork-demos-$n.txt)
	rframes=$(grep -c '^F ' /tmp/t2kval-cmp-ref-demos-$n.txt)
	ns=$(first_diff /tmp/t2kval-cmp-fork-noseed-$n.txt /tmp/t2kval-cmp-ref-demos-$n.txt)
	echo "demo.$n: frames fork=$frames ref=$rframes; fork vs ref first differing line: $ns (unseeded fork), $fr (seeded fork)"
	[ "$ns" != none ] && paste -d'\n' <(sed -n "${ns}p" /tmp/t2kval-cmp-fork-noseed-$n.txt) <(sed -n "${ns}p" /tmp/t2kval-cmp-ref-demos-$n.txt) |
		awk 'NR==1{n=split($0,a," ")} NR==2{split($0,b," "); printf "  first differing fields (unseeded fork -> ref):"; for(i=1;i<=n;i++) if(a[i]!=b[i]) printf " %s->%s", a[i], b[i]; print ""}'
done
echo "## HALT lines"
grep -H HALT */state.txt
echo "## user files fork vs ref (clean first run)"
for f in tyrian.cfg tyrian.sav opentyrian.cfg; do
	echo "$f: $(cmpl fork-files/xdg/opentyrian2000/$f ref-files/xdg/opentyrian2000/$f identical)"
done
echo "## user files changed by a second run (cmp -l before after)"
for d in fork-files2 ref-files2 ref-files-from-fork fork-files-from-ref; do
	for f in tyrian.cfg tyrian.sav opentyrian.cfg; do
		echo "$d $f: $(cmpl $d/before/$f $d/xdg/opentyrian2000/$f unchanged)"
	done
done
