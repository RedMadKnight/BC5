# BC5 exp 0451 (tag cp451): waits, releases and draws/dispatches between a piece's dword and a later piece. usage: python -I between.py <dir> <probe prefix> <first piece> <last piece> <first dword>
# Offline only; reads files on the laptop. Inputs are private (devcoredumps, the timeout probe's piece dumps): never commit them.
# Packet layouts: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7). TODO(verify): opcode names
# marked with "?" and the meaning of CP_IB1_BUFSZ (left to fetch) and CP_IB1_CMD_BUFSZ (IB size), read from these dumps only.
import sys,struct,glob,re
d,pfx,a,b,start=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
for k in range(a,b+1):
    f=glob.glob("%s/%s.piece-%02d-*.bin"%(d,pfx,k)) or glob.glob("%s/%s.piece-%d-*.bin"%(d,pfx,k))
    w=struct.unpack('<%dI'%(len(open(f[0],'rb').read())//4),open(f[0],'rb').read()); i=0
    while i<len(w):
        h=w[i]
        if h==0xffff1000 or h>>30!=3: i+=1; continue
        op=(h>>8)&0xff; c=((h>>16)&0x3fff)+1; body=w[i+1:i+1+c]
        if not (k==a and i<start):
            if op==0x3c: print("piece %d dw %d WAIT fn%d 0x%x ref 0x%x"%(k,i,body[0]&7,body[1]|(body[2]&0xffff)<<32,body[3]))
            if op==0x49: print("piece %d dw %d RELEASE ev 0x%x dst %d 0x%x data 0x%x"%(k,i,body[0]&0x3f,(body[1]>>16)&3,body[2]|(body[3]&0xffff)<<32,body[4]))
            if op in (0x15,0x16,0x2d,0x27,0x2a,0x24,0x2c,0x38,0x35): print("piece %d dw %d draw/dispatch op 0x%x"%(k,i,op))
        i+=1+c
