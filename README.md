# Delta Force AI (AimMaster)

这是一个基于 YOLOv8/YOLO11 和 PID 控制算法的《三角洲行动》视觉辅助/自动瞄准项目。本项目仅供学习和研究计算机视觉与自动化控制算法使用，**请勿用于网络游戏作弊**。

## ✨ 功能特性

*   **高性能目标检测**: 使用 Ultralytics YOLO (v8/v11) 进行实时敌人检测。
*   **TensorRT 加速**: 支持将模型导出为 TensorRT (`.engine`) 格式，大幅提升推理速度（FPS）。
*   **平滑自瞄**: 内置 PID 控制器 (Proportional-Integral-Derivative)，实现拟人化的平滑鼠标移动，减少机械感。
*   **高度可配置**:
    *   支持头部/身体部位优先锁定 (`AIM_HEAD`)。
    *   可调节的视场角 (FOV) 和检测范围。
    *   可调节的 PID 参数 (`Kp`, `Ki`, `Kd`) 以适应不同的鼠标灵敏度。
    *   支持按键触发 (默认右键)。
*   **高效截屏**: 使用 `mss` 库进行高速屏幕捕获。

## 🛠️ 环境要求

*   Windows 10/11
*   NVIDIA 显卡 (建议 RTX 3060 及以上以获得最佳 TensorRT 性能)
*   Python 3.8+
*   CUDA & cuDNN (用于 GPU 加速)

## 📦 安装与配置

1.  **克隆项目**
    ```bash
    git clone <repository_url>
    cd aimmaster
    ```

2.  **安装依赖**
    建议使用 Conda 创建虚拟环境：
    ```bash
    conda create -n aimbot python=3.10
    conda activate aimbot
    pip install ultralytics mss pywin32 numpy opencv-python
    ```
    *注意：如果要使用 TensorRT，请确保安装了对应 CUDA 版本的 PyTorch 和 TensorRT 库。*

## 🚀 快速开始

### 1. 数据集准备 (可选)
如果你有自己的数据集，请将其放在 `my_yolo_dataset/` 目录下，并确保 `data.yaml` 配置正确。
可以使用 `split_data.py` (如果有) 来划分训练集和验证集。

### 2. 模型训练
运行 `train.py` 开始训练模型。你可以根据显卡显存调整 `batch` 大小。
```bash
python train.py
```
训练完成后，模型将保存在 `runs/detect/delta_force_vX/weights/best.pt`。

### 3. 模型加速 (TensorRT)
为了获得极致的推理速度，建议将 `.pt` 模型转换为 `.engine` 格式。
修改 `convert_trt.py` 中的模型路径，然后运行：
```bash
python convert_trt.py
```
*注意：此过程可能需要几分钟，且会占用大量显存。*

### 4. 启动辅助
修改 `main.py` 中的配置：
*   `MODEL_PATH`: 设置为你的模型路径 (推荐使用 `.engine` 文件)。
*   `AIM_KEY`: 设置触发按键 (默认 0x02 为鼠标右键)。
*   `PID_KP`, `PID_KI`, `PID_KD`: 根据需要调整 PID 参数。

运行主程序：
```bash
python main.py
```

## ⚙️ 核心配置说明 (`main.py`)

| 变量名 | 说明 | 默认值 |
| :--- | :--- | :--- |
| `MODEL_PATH` | 模型文件路径 (.pt 或 .engine) | `'runs/.../best.engine'` |
| `AIM_ENABLED` | 是否开启自瞄 | `True` |
| `AIM_KEY` | 触发自瞄的按键代码 (Win32 API) | `0x02` (右键) |
| `AIM_HEAD` | 是否优先锁头 | `True` |
| `SHOW_WINDOW` | 是否显示检测窗口 (会降低 FPS) | `False` |
| `AIM_FOV` | 自瞄生效的视场范围 (像素) | `200` |
| `PID_KP` | PID 比例系数 (响应速度) | `0.60` |
| `LOCK_STICKINESS` | 目标丢失后的粘性范围 | `40` |

## ⚠️ 免责声明 (Disclaimer)

**本项目仅用于教育和技术研究目的。**

*   作者不对使用本项目造成的任何后果负责，包括但不限于游戏账号封禁、法律纠纷等。
*   请遵守游戏用户协议，维护良好的游戏环境。
*   **严禁将本项目用于任何商业用途或破坏游戏公平性的行为。**

---
*Created by AimMaster Team*
