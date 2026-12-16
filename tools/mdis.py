import sys
F={'fe':'work/dis_fe.txt','exe':'work/dis_exe.txt','game':'work/dis_game.txt'}
def fn(w,a,z):
    for l in open(F[w]):
        try: x=int(l[:8],16)
        except ValueError: continue
        if a<=x<z: print(l.rstrip())
if __name__=='__main__':
    w=sys.argv[1]
    for p in sys.argv[2:]: a,z=p.split('-'); fn(w,int(a,16),int(z,16)); print('=====')
