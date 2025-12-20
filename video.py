import cv2
import os

# ================= 配置区域 =================
VIDEO_DIR = 'video'
OUTPUT_DIR = 'battle_images'
INTERVAL_SECONDS = 1.0 
VALID_EXTENSIONS = ('.mp4', '.mkv', '.avi', '.mov', '.flv')

# [新增] 历史记录文件路径
HISTORY_FILE = 'processed_history.txt'
# [新增] 是否强制重新处理所有视频？(改为 True 则无视历史记录)
FORCE_RERUN = False 
# ===========================================

def load_processed_history():
    """读取已经处理过的视频列表"""
    if not os.path.exists(HISTORY_FILE):
        return set()
    with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
        # 读取每一行，去除换行符，存入集合
        return set(line.strip() for line in f if line.strip())

def append_to_history(video_filename):
    """将处理完的视频名写入记录"""
    with open(HISTORY_FILE, 'a', encoding='utf-8') as f:
        f.write(video_filename + '\n')

def process_videos():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"已创建输出目录: {OUTPUT_DIR}")

    # 1. 获取视频列表
    video_files = [f for f in os.listdir(VIDEO_DIR) if f.lower().endswith(VALID_EXTENSIONS)]
    
    if not video_files:
        print(f"警告: 在 '{VIDEO_DIR}' 文件夹里没找到视频文件！")
        return

    # 2. [新增] 读取历史记录
    processed_set = load_processed_history()
    if FORCE_RERUN:
        print("⚠️ 警告: 已开启 FORCE_RERUN，将重新处理所有视频！")
        processed_set.clear()

    # 计算一下还有多少个新视频需要跑
    new_videos = [v for v in video_files if v not in processed_set]
    print(f"扫描到 {len(video_files)} 个视频。")
    print(f"其中 {len(video_files) - len(new_videos)} 个已处理，{len(new_videos)} 个新增待处理。\n")

    if not new_videos:
        print("🎉 没有新视频需要处理！")
        return

    total_images_saved = 0

    # 3. 循环处理
    for i, video_file in enumerate(new_videos):
        video_path = os.path.join(VIDEO_DIR, video_file)
        video_name_pure = os.path.splitext(video_file)[0]
        
        print(f"[{i+1}/{len(new_videos)}] 正在处理新视频: {video_file} ...")
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print(f"  -> 无法打开视频，跳过。")
            continue

        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps == 0:
            print("  -> 无法读取FPS，跳过。")
            continue

        frame_interval = max(1, int(fps * INTERVAL_SECONDS))
        current_frame = 0
        saved_count = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break 

            if current_frame % frame_interval == 0:
                # 检查文件名防止覆盖 (可选优化，稍微增加一点IO耗时但更安全)
                out_name = f"{video_name_pure}_{saved_count:05d}.jpg"
                out_path = os.path.join(OUTPUT_DIR, out_name)
                
                # 如果你想覆盖旧图，保留这一行即可
                cv2.imwrite(out_path, frame)
                saved_count += 1
                total_images_saved += 1
            
            current_frame += 1

        cap.release()
        
        # [新增] 关键步骤：处理完一个，就记入小本本
        append_to_history(video_file)
        print(f"  -> 完成。提取了 {saved_count} 张。已记录到历史文件。")

    print(f"\n========================================")
    print(f"新增处理完毕！本次共生成 {total_images_saved} 张图片。")

if __name__ == "__main__":
    if not os.path.exists(VIDEO_DIR):
        os.makedirs(VIDEO_DIR)
        print(f"请创建 '{VIDEO_DIR}' 文件夹。")
    else:
        process_videos()