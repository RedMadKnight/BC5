# BC5 exp 0451: copies a unit unchanged (a control build: the file is compiled as a unit of its own).
import shutil, sys
shutil.copyfile(sys.argv[1], sys.argv[2])
