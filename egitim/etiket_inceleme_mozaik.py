# Yardımcı: otomatik etiketli kutuları numaralı mozaiklere döker (gözle inceleme için).
# 2026-11-27 veri temizliğinde kullanıldı. Kullanım: python egitim/etiket_inceleme_mozaik.py <cikti_klasoru>
# Not: <cikti_klasoru>/inceleme/ altına yazar; klasör önceden oluşturulmalı.
import os,glob,cv2,numpy as np,json,sys
S=sys.argv[1]; K='data/processed/kkd_v3'
gruplar={'hj_eldiven':('hj',0),'hj_maske':('hj',3),'mask_eldiven':('mask',0),'mask_kask':('mask',1),'mask_yelek':('mask',4)}
liste=[]
for ad,(src,cls) in gruplar.items():
    for sp in ['train','val','test']:
        L=f'{K}/labels/{sp}'
        for f in sorted(os.listdir(L)):
            if not f.startswith(src+'_'): continue
            for i,l in enumerate(open(os.path.join(L,f))):
                p=l.split()
                if int(p[0])==cls: liste.append(dict(grup=ad,sp=sp,dosya=f,satir=i,kutu=list(map(float,p[1:]))))
json.dump(liste,open(f'{S}/inceleme/liste.json','w'))
T=120;C=12
def kes(it):
    im=cv2.imread(glob.glob(f"{K}/images/{it['sp']}/{it['dosya'][:-4]}.*")[0]);h,w=im.shape[:2]
    x,y,bw,bh=it['kutu']; m=1.8
    x1,y1,x2,y2=int((x-bw*m/2)*w),int((y-bh*m/2)*h),int((x+bw*m/2)*w),int((y+bh*m/2)*h)
    a=im[max(0,y1):y2,max(0,x1):x2].copy()
    # kutuyu çiz
    bx1,by1=int((x-bw/2)*w)-max(0,x1),int((y-bh/2)*h)-max(0,y1)
    cv2.rectangle(a,(bx1,by1),(bx1+int(bw*w),by1+int(bh*h)),(0,255,0),max(1,a.shape[1]//80))
    a=cv2.resize(a,(T,T)); cv2.rectangle(a,(0,0),(38,18),(0,0,0),-1); return a
for g in gruplar:
    idx=[i for i,it in enumerate(liste) if it['grup']==g]
    for s in range(0,len(idx),96):
        parca=idx[s:s+96]; cr=[]
        for i in parca:
            a=kes(liste[i]); cv2.putText(a,str(i),(2,14),0,0.45,(255,255,255),1); cr.append(a)
        while len(cr)%C: cr.append(np.zeros((T,T,3),np.uint8))
        cv2.imwrite(f'{S}/inceleme/{g}_{s//96}.jpg',np.vstack([np.hstack(cr[r:r+C]) for r in range(0,len(cr),C)]))
    print(g,len(idx))
