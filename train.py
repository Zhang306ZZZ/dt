from ultralytics import YOLO
import multiprocessing

if __name__ == '__main__':
    # Windows 系统下的多进程保护（必写）
    multiprocessing.freeze_support()

    model = YOLO('yolov8n.pt')

    print("🚀 开始训练 ...")
    
    results = model.train(
        # 1. 基础配置
        data='my_yolo_dataset/data.yaml', 
        epochs=100,      
        patience=50,
        imgsz=640,       
        batch=16,        
        workers=4,       
        device=0,        
        name='delta_force_v6', 
        
        scale=0.8,       
        degrees=15.0,    
        fliplr=0.5,      
        mosaic=1.0,      
        mixup=0.1,
        
        amp=True,        
        exist_ok=True    
    )
    
    print("✅ 训练完成！")