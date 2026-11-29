# Train/val/test/dış test arasında birebir aynı (MD5) görsel var mı kontrol eder.
# Kullanım: python scripts/sizinti_kontrol.py data/processed
import hashlib, os, sys, collections, re
kok = sys.argv[1]
sets = {'train':f'{kok}/kkd_v3/images/train','val':f'{kok}/kkd_v3/images/val','test':f'{kok}/kkd_v3/images/test','dis':f'{kok}/kkd_dis_test_v3/images/test'}
if not os.path.isdir(sets['dis']):
    d=f'{kok}/kkd_dis_test_v3/images'; sub=os.listdir(d); sets['dis']=os.path.join(d,sub[0])
h=collections.defaultdict(set); kaynak=collections.Counter()
for s,p in sets.items():
    for f in os.listdir(p):
        fp=os.path.join(p,f)
        with open(fp,'rb') as fh: h[hashlib.md5(fh.read()).hexdigest()].add(s)
        if s!='train': kaynak[(s,os.path.realpath(fp).split('/raw/')[-1].split('/')[0])]+=1
print('sayılar:',{s:len(os.listdir(p)) for s,p in sets.items()})
c=collections.Counter(tuple(sorted(v)) for v in h.values() if len(v)>1)
print('aynı içerikli görsel çakışmaları:',dict(c) or 'yok')
print('test/dış kaynakları:',dict(kaynak))
