# Yakın plan ince ayar — yarıda bırakıldı

- 10.11.2026 22:47'de PC kapatılacağı için 9/20 epoch'ta durduruldu.
- En iyi epoch (8) ağırlığı: `modeller/kkd_yolo26s_yakin_ara.pt`
- Val (yakın plan): mAP50=0.824, mAP50-95=0.571, P=0.819, R=0.763
- Test değerlendirmesi henüz yapılmadı.

## Devam ettirme

Optimizer durumu dahil tam checkpoint sadece bu bilgisayarda: `runs/yolo26s_yakin/weights/last.pt` (git dışı, 100 MB).

```bash
.venv/bin/python -c "from ultralytics import YOLO; YOLO('runs/yolo26s_yakin/weights/last.pt').train(resume=True)"
```

Bitince test:

```bash
.venv/bin/python -c "from ultralytics import YOLO; m=YOLO('runs/yolo26s_yakin/weights/best.pt').val(data='data/kkd_yakin.yaml', split='test'); print(m.box.map50, m.box.map)"
```
