import cv2
import numpy as np
import mss
from ultralytics import YOLO
import time
import win32api, win32con, win32gui
import ctypes

# ================= 🛡️ DPI 修复 =================
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

# ================= ⚙️ 核心配置区 =================
MODEL_PATH = 'runs/detect/delta_force_v4/weights/best.engine' 
GRAB_SIZE = 640
CENTER = GRAB_SIZE // 2 

SCREEN_WIDTH = 2560
SCREEN_HEIGHT = 1440

AIM_ENABLED = True
AIM_KEY = 0x02           # 右键

# 🎯 锁头开关
AIM_HEAD = True          

# 🖥️ 可视化窗口开关
SHOW_WINDOW = False    

AIM_FOV = 200            

# PID 参数
PID_KP = 0.60  
PID_KI = 0.00
PID_KD = 0.005  

FORCE_OFFSET_HEAD = 0    
FORCE_OFFSET_BODY = 0   

# 🔒 粘性参数
LOCK_STICKINESS = 40     # 像素：粘性范围

# 帧数容忍度
# 如果目标丢失，允许等待多少帧，防止抢鼠标
LOCK_TOLERANCE_FRAMES = 10 

# =========================================================

class PIDController:
    def __init__(self, kp, ki, kd):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.prev_error_x = 0
        self.prev_error_y = 0
        self.prev_time = time.time()
        
    def compute(self, target_x, target_y, center_x, center_y):
        current_time = time.time()
        dt = current_time - self.prev_time
        if dt <= 0: return 0, 0
        error_x = target_x - center_x
        error_y = target_y - center_y
        derivative_x = (error_x - self.prev_error_x) / dt
        derivative_y = (error_y - self.prev_error_y) / dt
        output_x = (self.kp * error_x) + (self.kd * derivative_x)
        output_y = (self.kp * error_y) + (self.kd * derivative_y)
        self.prev_error_x = error_x
        self.prev_error_y = error_y
        self.prev_time = current_time
        return output_x, output_y

    def reset(self):
        self.prev_time = time.time()
        self.prev_error_x = 0
        self.prev_error_y = 0

print(f"🚀 桌面分辨率: {SCREEN_WIDTH}x{SCREEN_HEIGHT}")
print(f"🚀 帧数容忍度: {LOCK_TOLERANCE_FRAMES} 帧")

model = YOLO(MODEL_PATH, task='detect')
pid = PIDController(PID_KP, PID_KI, PID_KD)
sct = mss.mss()
monitor = {
    "top": (SCREEN_HEIGHT - GRAB_SIZE) // 2,
    "left": (SCREEN_WIDTH - GRAB_SIZE) // 2,
    "width": GRAB_SIZE,
    "height": GRAB_SIZE
}

def move_mouse(x, y):
    if x == 0 and y == 0: return
    win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(x), int(y), 0, 0)

def key_pressed(key_code):
    return win32api.GetAsyncKeyState(key_code) < 0

window_name = "DeltaForce AI"
if SHOW_WINDOW:
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 320, 320)
    cv2.moveWindow(window_name, 0, 0)

# === 🧠 记忆模块变量 ===
last_lock_pos = None      # 上一帧锁定的位置 (x, y)
last_lock_frame_idx = 0   # 上一次锁定时的帧号
frame_count = 0           # 全局帧计数器

while True:
    t_start = time.time()
    frame_count += 1  # 每一帧计数加1
    
    img = np.ascontiguousarray(np.array(sct.grab(monitor))[:, :, :3])
    
    if SHOW_WINDOW:
        cv2.line(img, (CENTER, 0), (CENTER, GRAB_SIZE), (0, 255, 0), 1) 
        cv2.line(img, (0, CENTER), (GRAB_SIZE, CENTER), (0, 255, 0), 1) 
        cv2.circle(img, (CENTER, CENTER), AIM_FOV, (255, 255, 255), 1)

    results = model.predict(img, imgsz=GRAB_SIZE, conf=0.4, verbose=False, half=True)
    
    heads_in_fov = []
    bodies_in_fov = []

    for r in results:
        boxes = r.boxes
        for box in boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
            cls = int(box.cls[0]) 
            
            if SHOW_WINDOW:
                color = (0, 0, 255) if cls == 0 else (0, 255, 255)
                cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)

            cx = (x1 + x2) // 2
            box_h = y2 - y1
            
            if cls == 1: 
                cy = int(y1 + box_h * 0.6) + FORCE_OFFSET_HEAD
            elif cls == 0: 
                ratio = 0.2 if AIM_HEAD else 0.5 
                cy = int(y1 + box_h * ratio) + FORCE_OFFSET_BODY

            if SHOW_WINDOW:
                cv2.circle(img, (cx, cy), 3, (0, 0, 255), -1)

            dist = np.sqrt((cx - CENTER)**2 + (cy - CENTER)**2)
            
            if dist < AIM_FOV:
                if cls == 1:
                    if AIM_HEAD:
                        heads_in_fov.append((dist, cx, cy))
                else:
                    bodies_in_fov.append((dist, cx, cy))

    # === 🧠 智能决策层 (帧数记忆) ===
    target_x, target_y = None, None
    target_type = "NONE"
    is_holding = AIM_ENABLED and key_pressed(AIM_KEY)
    
    def dist_to_last_lock(item):
        if last_lock_pos is None: return 9999
        return np.sqrt((item[1] - last_lock_pos[0])**2 + (item[2] - last_lock_pos[1])**2)

    # 计算自上次锁定以来过了多少帧
    frames_since_lock = frame_count - last_lock_frame_idx

    # 启用条件：按键中 + 有记忆 + 丢失帧数在容忍范围内
    use_sticky = is_holding and last_lock_pos is not None and (frames_since_lock < LOCK_TOLERANCE_FRAMES)

    if use_sticky:
        all_targets = []
        if heads_in_fov: all_targets.extend(heads_in_fov)
        if bodies_in_fov: all_targets.extend(bodies_in_fov)
        
        # 找记忆点附近的
        sticky_candidates = [t for t in all_targets if dist_to_last_lock(t) < LOCK_STICKINESS]
        
        if sticky_candidates:
            # 找到了！
            sticky_candidates.sort(key=dist_to_last_lock)
            _, target_x, target_y = sticky_candidates[0]
            target_type = "LOCKED"
        else:
            # 没找到，但在容忍帧数内，进入等待模式
            target_x, target_y = None, None 
            target_type = "WAITING"
            
    else:
        # 自由索敌
        if heads_in_fov:
            heads_in_fov.sort(key=lambda x: x[0])
            _, target_x, target_y = heads_in_fov[0]
            target_type = "HEAD"
        elif bodies_in_fov:
            bodies_in_fov.sort(key=lambda x: x[0])
            _, target_x, target_y = bodies_in_fov[0]
            target_type = "BODY"

    # === 执行移动 ===
    if target_x is not None and is_holding:
        if SHOW_WINDOW:
            cv2.line(img, (CENTER, CENTER), (target_x, target_y), (0, 215, 255), 1)
        
        # 更新记忆：当前位置 + 当前帧号
        last_lock_pos = (target_x, target_y)
        last_lock_frame_idx = frame_count 
        
        move_x, move_y = pid.compute(target_x, target_y, CENTER, CENTER)
        
        if abs(target_x - CENTER) < 2 and abs(target_y - CENTER) < 2:
            move_x, move_y = 0, 0
            
        move_mouse(move_x, move_y)
    
    elif target_type == "WAITING" and is_holding:
        pid.prev_time = time.time()
        pass
        
    else:
        # 没目标或松开键，彻底重置
        pid.reset()
        last_lock_pos = None
        last_lock_frame_idx = 0

    # === 显示层 ===
    if SHOW_WINDOW:
        fps = 1 / (time.time() - t_start + 0.00001)
        
        color_txt = (0, 255, 0)
        if target_type == "HEAD" or target_type == "LOCKED": color_txt = (0, 215, 255)
        if target_type == "WAITING": color_txt = (0, 0, 255)
            
        cv2.putText(img, f"FPS: {fps:.0f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(img, f"LOCK: {target_type}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_txt, 2)
        
        # 画出记忆点 (紫色圈) - 只要在容忍帧数内都画
        if last_lock_pos and (frame_count - last_lock_frame_idx < LOCK_TOLERANCE_FRAMES):
            cv2.circle(img, (int(last_lock_pos[0]), int(last_lock_pos[1])), 5, (255, 0, 255), 2)

        cv2.imshow(window_name, img)
        hwnd = win32gui.FindWindow(None, window_name)
        if hwnd:
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 0, 0, 0, 0, 
                                 win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_SHOWWINDOW)

        if cv2.waitKey(1) & 0xFF == ord('q'): break
    else:
        if win32api.GetAsyncKeyState(win32con.VK_END) < 0:
            break

cv2.destroyAllWindows()