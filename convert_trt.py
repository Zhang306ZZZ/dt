from ultralytics import YOLO

# 请确保路径是对的
model = YOLO('runs/detect/delta_force_v6/weights/best.pt') 

print("🚀 正在将模型编译为 TensorRT (.engine)... 这需要几分钟，显卡风扇会狂转，请耐心等待！")

# 2. 开始转换
# format='engine': 转换为 TensorRT
# device=0: 使用你的 RTX 4060
# half=True: 开启半精度 (FP16)，速度翻倍且精度几乎不变
model.export(format='engine', device=0, half=True, imgsz=640)

print("✅ 编译完成！新模型应该在 weights 文件夹里，后缀是 .engine")