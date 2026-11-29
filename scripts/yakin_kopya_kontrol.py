# Train ile val/test/dış test arasında görsel olarak neredeyse aynı (dHash) görselleri sayar.
# Kullanım: python scripts/yakin_kopya_kontrol.py data/processed
import os, sys, cv2, numpy as np
kok=sys.argv[1]
S={'train':f'{kok}/kkd_v3/images/train','val':f'{kok}/kkd_v3/images/val','test':f'{kok}/kkd_v3/images/test','dis':f'{kok}/kkd_dis_test_v3/images/test'}
def dh(p):
    g=cv2.imread(p,cv2.IMREAD_GRAYSCALE)
    if g is None: return None
    g=cv2.resize(g,(17,16),interpolation=cv2.INTER_AREA)
    return np.packbits((g[:,1:]>g[:,:-1]).flatten())
H={}
for s,p in S.items():
    fs=sorted(os.listdir(p)); v=[(f,dh(os.path.join(p,f))) for f in fs]
    v=[x for x in v if x[1] is not None]
    H[s]=([x[0] for x in v],np.stack([x[1] for x in v]))
tr=np.unpackbits(H['train'][1],axis=1).astype(np.uint8)
for s in ['val','test','dis']:
    q=np.unpackbits(H[s][1],axis=1).astype(np.uint8)
    d=(q[:,None,:]!=tr[None,:,:]).sum(2) if len(q)*len(tr)<3e7 else None
    if d is None:
        mins=np.array([ (qq[None,:]!=tr).sum(1).min() for qq in q])
    else: mins=d.min(1)
    n=len(q)
    print(f'{s}: {n} görsel | train\'e çok yakın (≤5/256 bit): {(mins<=5).sum()} ({(mins<=5).mean()*100:.1f}%) | ≤12: {(mins<=12).sum()} ({(mins<=12).mean()*100:.1f}%)')
