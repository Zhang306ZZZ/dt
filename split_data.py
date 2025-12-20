import os
import shutil
import random

# ================= 配置区域 =================
# 你的原始文件夹（里面现在应该有 jpg, json 和 txt）
SOURCE_DIR = './battle_images'
# 导出的目标文件夹
OUTPUT_DIR = './my_yolo_dataset'
# ===========================================

def extract_and_split():
    # 1. 创建 YOLO 标准目录结构
    for split in ['train', 'val']:
        os.makedirs(f"{OUTPUT_DIR}/{split}/images", exist_ok=True)
        os.makedirs(f"{OUTPUT_DIR}/{split}/labels", exist_ok=True)

    # 2. 扫描所有 .txt 标签文件
    valid_pairs = []
    print(f"正在扫描 {SOURCE_DIR} ...")

    for filename in os.listdir(SOURCE_DIR):
        if filename.endswith('.txt') and filename != 'classes.txt':
            txt_path = os.path.join(SOURCE_DIR, filename)
            
            # 过滤1：排除空文件（防止把没标的空图加进去作为负样本）
            # 对于第一版模型，我们需要纯正的正样本
            if os.path.getsize(txt_path) == 0:
                continue

            # 找对应的图片 (支持 jpg/png)
            base_name = os.path.splitext(filename)[0]
            img_name = None
            if os.path.exists(os.path.join(SOURCE_DIR, base_name + '.jpg')):
                img_name = base_name + '.jpg'
            elif os.path.exists(os.path.join(SOURCE_DIR, base_name + '.png')):
                img_name = base_name + '.png'

            if img_name:
                valid_pairs.append((img_name, filename))

    print(f"共找到 {len(valid_pairs)} 组有效标注数据。")
    
    if len(valid_pairs) == 0:
        print("错误：没找到有效的 txt 文件！请先在 X-AnyLabeling 里点击 Export -> Export YOLO Labels。")
        return

    # 3. 随机打乱并按 9:1 切分
    random.shuffle(valid_pairs)
    split_idx = int(len(valid_pairs) * 0.9)
    train_set = valid_pairs[:split_idx]
    val_set = valid_pairs[split_idx:]

    # 4. 复制文件
    def copy_to(pairs, split):
        for img, txt in pairs:
            shutil.copy(f"{SOURCE_DIR}/{img}", f"{OUTPUT_DIR}/{split}/images/{img}")
            shutil.copy(f"{SOURCE_DIR}/{txt}", f"{OUTPUT_DIR}/{split}/labels/{txt}")
    
    copy_to(train_set, 'train')
    copy_to(val_set, 'val')

    # 5. 生成 data.yaml
    yaml_content = f"""
path: {os.path.abspath(OUTPUT_DIR)}
train: train/images
val: val/images
nc: 2
names: ['body', 'head']
"""
    with open(f"{OUTPUT_DIR}/data.yaml", 'w') as f:
        f.write(yaml_content)

    print(f"成功！已提取 {len(train_set)} 张训练集, {len(val_set)} 张验证集。")
    print(f"数据已准备好，位于: {OUTPUT_DIR}")

if __name__ == '__main__':
    extract_and_split()