# BC5 exp 0451 (tag cp451): list the packets of one dumped piece or root. usage: python -I pk.py <piece.bin> [from] [to]
# Offline only; reads files on the laptop. Inputs are private (devcoredumps, the timeout probe's piece dumps): never commit them.
# Packet layouts: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7). TODO(verify): opcode names
# marked with "?" and the meaning of CP_IB1_BUFSZ (left to fetch) and CP_IB1_CMD_BUFSZ (IB size), read from these dumps only.
import sys,struct
N={0x10:"NOP",0x15:"DISPATCH_DIRECT",0x16:"DISPATCH_INDIRECT",0x22:"COND_EXEC",0x28:"CONTEXT_CONTROL",0x2d:"DRAW_INDEX_AUTO",0x37:"WRITE_DATA",0x3c:"WAIT_REG_MEM",0x3f:"INDIRECT_BUFFER",0x40:"COPY_DATA",0x46:"EVENT_WRITE",0x49:"RELEASE_MEM",0x58:"ACQUIRE_MEM",0x59:"REWIND",0x63:"0x63(LOAD_SH_REG_INDEX?)",0x68:"SET_CONFIG_REG",0x69:"SET_CONTEXT_REG",0x76:"SET_SH_REG",0x79:"SET_UCONFIG_REG",0x7a:"SET_UCONFIG_REG_INDEX",0x9f:"0x9f",0x27:"DRAW_INDEX_OFFSET_2",0x2a:"DRAW_INDEX_2",0x35:"0x35",0x38:"0x38",0x24:"0x24",0x2c:"0x2c",0x5e:"0x5e",0x5f:"0x5f",0x61:"0x61",0x50:"DMA_DATA",0x12:"CLEAR_STATE",0x26:"INDEX_BASE?",0x13:"0x13",0x2f:"NUM_INSTANCES",0x11:"0x11"}
f=sys.argv[1]; lo=int(sys.argv[2]) if len(sys.argv)>2 else 0; hi=int(sys.argv[3]) if len(sys.argv)>3 else 1<<30
b=open(f,'rb').read(); w=struct.unpack('<%dI'%(len(b)//4),b)
i=0
while i<len(w):
    h=w[i]
    if h==0xffff1000: 
        if lo<=i<hi: print("%4d NOP1"%i)
        i+=1; continue
    if h>>30!=3:
        if lo<=i<hi: print("%4d raw %08x"%(i,h))
        i+=1; continue
    op=(h>>8)&0xff; c=((h>>16)&0x3fff)+1; body=w[i+1:i+1+c]
    s=" ".join("%08x"%x for x in body[:9])
    x=""
    if op==0x3c and len(body)>=6:
        fn=body[0]&7; x="  [fn %d %s addr 0x%x ref 0x%x mask 0x%x]"%(fn,"mem" if body[0]>>4&1 else "reg",body[1]|(body[2]&0xffff)<<32,body[3],body[4])
    if op==0x49 and len(body)>=6:
        x="  [event 0x%x dst_sel %d data_sel %d addr 0x%x data 0x%x]"%(body[0]&0x3f,(body[1]>>16)&3,body[1]>>29,body[2]|(body[3]&0xffff)<<32,body[4])
    if op==0x37 and len(body)>=3:
        x="  [dst_sel %d addr 0x%x data %s]"%((body[0]>>8)&0xf,body[1]|(body[2]&0xffff)<<32," ".join("%x"%v for v in body[3:6]))
    if op==0x3f: x="  [-> 0x%x size %d chain %d]"%(body[0]|(body[1]&0xffff)<<32,body[2]&0xfffff,body[2]>>20&1)
    if lo<=i<hi: print("%4d %-22s n%-3d %s%s"%(i,N.get(op,"0x%02x"%op),c,s,x))
    i+=1+c
