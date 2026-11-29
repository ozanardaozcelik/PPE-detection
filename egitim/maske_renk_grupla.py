# Yardımcı: Face Mask kaynaklı maske kutularını renge göre gruplar (beyaz/mavi/koyu/renkli/gri).
# 2026-11-27 veri temizliğinde ön ayıklama için kullanıldı. Kullanım: python egitim/maske_renk_grupla.py <cikti_klasoru>
import os,glob,cv2,numpy as np,json,sys,collections
S=sys.argv[1]; K='data/processed/kkd_v3'
out=[]
for sp in ['train','val','test']:
    L=f'{K}/labels/{sp}'
    for f in sorted(os.listdir(L)):
        if not f.startswith('mask_'): continue
        sat=open(f'{L}/{f}').read().splitlines()
        if not any(s.startswith('3 ') for s in sat): continue
        im=cv2.imread(glob.glob(f"{K}/images/{sp}/{f[:-4]}.*")[0]); h,w=im.shape[:2]
        for j,s in enumerate(sat):
            p=s.split()
            if p[0]!='3': continue
            x,y,bw,bh=map(float,p[1:])
            # alt-orta bölge (maske yüzün alt yarısında)
            x1,x2=int((x-bw*0.3)*w),int((x+bw*0.3)*w); y1,y2=int((y)*h),int((y+bh*0.35)*h)
            a=im[max(0,y1):max(y1+1,y2),max(0,x1):max(x1+1,x2)]
            hsv=cv2.cvtColor(a,cv2.COLOR_BGR2HSV).reshape(-1,3).astype(float)
            H,Sa,V=np.median(hsv,0)
            if V<70: g='koyu'
            elif Sa<45 and V>=120: g='beyaz'
            elif 85<=H<=115 and Sa>=45: g='mavi'
            elif Sa<45: g='gri'
            else: g='renkli'
            out.append(dict(sp=sp,dosya=f,satir=j,kutu=[x,y,bw,bh],g=g,px=int(bw*w),H=H,S=Sa,V=V))
json.dump(out,open(f'{S}/maske_liste.json','w'))
print(collections.Counter(o['g'] for o in out), 'toplam',len(out))
print('küçük(<20px) oranı', np.mean([o['px']<20 for o in out]).round(2))
