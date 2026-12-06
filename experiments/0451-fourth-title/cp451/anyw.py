# BC5 exp 0451 (tag cp451): any non-wait packet whose body holds an address in [lo, hi). usage: LO=0x.. HI=0x.. python -I anyw.py <glob>...
# Offline only; reads files on the laptop. Inputs are private (devcoredumps, the timeout probe's piece dumps): never commit them.
# Packet layouts: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7). TODO(verify): opcode names
# marked with "?" and the meaning of CP_IB1_BUFSZ (left to fetch) and CP_IB1_CMD_BUFSZ (IB size), read from these dumps only.
import sys,struct,glob,os
import os
lo,hi=int(os.environ["LO"],16),int(os.environ["HI"],16)
for f in sorted(sum([glob.glob(a) for a in sys.argv[1:]],[])):
    b=open(f,'rb').read(); w=struct.unpack('<%dI'%(len(b)//4),b); i=0
    while i<len(w):
        h=w[i]
        if h==0xffff1000 or h>>30!=3: i+=1; continue
        op=(h>>8)&0xff; c=((h>>16)&0x3fff)+1; B=w[i+1:i+1+c]
        # scan every 64-bit pair in the body for an address in range (catches DMA_DATA, COPY_DATA, ATOMIC, user data)
        for j in range(len(B)-1):
            a=B[j]|(B[j+1]&0xffff)<<32
            if lo<=a<hi and op not in (0x3c,0x49,0x79):
                print("%s dw %d op 0x%02x n%d body[%d] -> 0x%x : %s"%(os.path.basename(f)[:60],i,op,c,j,a," ".join("%08x"%x for x in B[:8])))
        i+=1+c
