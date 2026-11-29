from ultralytics import YOLO
m=YOLO('modeller/kkd_yolo26s_yakin_eldiven_v3.pt')
m.train(data='data/kkd_v3.yaml',epochs=14,patience=5,imgsz=640,batch=16,workers=4,optimizer='SGD',lr0=0.003,lrf=0.1,
        momentum=0.937,weight_decay=0.0005,warmup_epochs=1.0,close_mosaic=2,amp=True,
        project='runs',name='yolo26s_yakin_eldiven_v4',exist_ok=True,plots=True)
