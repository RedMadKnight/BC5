# BC5 exp 0451 (c14, tags tl451s/tl451x): part p of mktl451.py (see there). usage: python3 -I mktn451p.py <in> <out>
import os, runpy, sys

sys.argv = [sys.argv[0], "p"] + sys.argv[1:]
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mktl451.py"), run_name="__main__")
