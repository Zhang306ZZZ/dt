from ultralytics import YOLO

# 1. 加载你刚才训练好的最佳权重
model_path = 'runs/detect/delta_force_v5/weights/best.pt' 

model = YOLO(model_path)

# 2. 导出为 ONNX 格式
# opset=12 是兼容性最好的版本
print("正在导出模型，请稍候...")
model.export(format='onnx', opset=12)
print("✅ 导出成功")