# BC5 exp 0451 (c13, tag du451): part v of mkdu451.py (see there). usage: python3 -I mkdu451v.py <in> <out>
import os, runpy, sys

sys.argv = [sys.argv[0], "v"] + sys.argv[1:]
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mkdu451.py"), run_name="__main__")
