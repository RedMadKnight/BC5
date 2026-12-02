# How bake 0448f was merged (2026-12-01, the laptop)

1. Base: KytyPlus f266548 + the old 0001 + 0002 (repository commit 9b57d9de; tree diff 8a9ed0cf, the base of priv113).
2. `git merge-file --diff3 -L shared -L base -L priv` for each file priv113 changed: ours = the shared tree after bake 0448d, theirs = priv113's finished source.
3. `resolve.py <merged> <out> "1=C,2=P,3=P,4=P,5=S,6=S,7=C,8=P,9=P,10=C,11=C,12=S,13=C,14=P,15=P,16=C" custom_unit.py` for the unit; videoOut.cpp "1=S,2=S".
4. `fixdc.py`: the DCC display block was added on both sides; priv113's kept with bake 0448d's fm448 bookkeeping.
5. The one declaration bake 0448a removed (`g_recovering`) taken out; `removed.py` and `dups.py` check what is left.
6. `tr448f.py`: the decision at start and the failed-submission rule.
7. `mkpatch.py ky0 new 0007-bc5-bake0448f.patch <files>`: the patch byte for byte (window.cpp is CRLF).
