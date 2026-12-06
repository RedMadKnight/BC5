# BC5 exp 0451 (tag cp451): every WAIT_REG_MEM / RELEASE_MEM / WRITE_DATA on a label page (the page given as the top 52 bits, default the run's label page). usage: python -I lab.py <glob>...
# Offline only; reads files on the laptop. Inputs are private (devcoredumps, the timeout probe's piece dumps): never commit them.
# Packet layouts: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7). TODO(verify): opcode names
# marked with "?" and the meaning of CP_IB1_BUFSZ (left to fetch) and CP_IB1_CMD_BUFSZ (IB size), read from these dumps only.
# every packet in the given files that writes or waits on a 0x100427xxxx label (and the counter 0x1055c002e0)
import sys,struct,glob,os
for f in sorted(sum([glob.glob(a) for a in sys.argv[1:]],[])):
    b=open(f,'rb').read(); w=struct.unpack('<%dI'%(len(b)//4),b); i=0
    while i<len(w):
        h=w[i]
        if h==0xffff1000 or h>>30!=3: i+=1; continue
        op=(h>>8)&0xff; c=((h>>16)&0x3fff)+1; body=w[i+1:i+1+c]
        a=None
        if op==0x3c and len(body)>=5: a=body[1]|(body[2]&0xffff)<<32; k="WAIT fn%d ref 0x%x"%(body[0]&7,body[3])
        elif op==0x49 and len(body)>=5: a=body[2]|(body[3]&0xffff)<<32; k="RELEASE_MEM ev 0x%x dst %d data 0x%x"%(body[0]&0x3f,(body[1]>>16)&3,body[4])
        elif op==0x37 and len(body)>=4: a=body[1]|(body[2]&0xffff)<<32; k="WRITE_DATA dst %d data 0x%x"%((body[0]>>8)&0xf,body[3])
        elif op==0x9f and len(body)>=4: a=body[0]|(body[1]&0xffff)<<32; k="0x9f %s"%" ".join("%x"%v for v in body[:5])
        if a is not None and (a>>12)==int(__import__("os").environ.get("LABEL_PAGE","0x1004278"),16): print("%-60s %5d 0x%x %s"%(os.path.basename(f),i,a,k))
        i+=1+c
