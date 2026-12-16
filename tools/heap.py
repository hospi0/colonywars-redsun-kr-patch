import struct,sys
sys.stdout.reconfigure(encoding='utf-8')
def walk(r):
    p=struct.unpack_from('<I',r,0x43910)[0]; out=[]
    while 0x80080000<p<0x80200000:
        a=struct.unpack_from('<3I',r,p&0x1fffff)
        if a[0]!=0x4d454d56: out.append((p,'끝')); break
        out.append((p,a[1]&1,a[1]&~3 if a[1]<0x80000000 else 0,a[2]))
        if a[1]>=0x80000000: break
        p=p+8+out[-1][2]
    return out
if __name__=='__main__':
    for s in ['로딩스크린','메인메뉴','메뉴','미션셀렉션','인게임','오프닝']:
        r=open(f'work/state/{s}/ram.bin','rb').read(); h=walk(r); print(s,len(h)); 
        for x in h[:6]: print('  ',[hex(y) if isinstance(y,int) else y for y in x])
        for x in h[-3:]: print('   …',[hex(y) if isinstance(y,int) else y for y in x])
