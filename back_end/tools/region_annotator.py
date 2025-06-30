import os
import cv2
import json
import tkinter as tk
import numpy as np
from tkinter import simpledialog
from datetime import datetime

# ===== 配置区域 =====
SCALE = 0.5  # 缩放比例，调整以适配屏幕
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../'))
EXAM_FOLDER = os.path.join(BASE_DIR, 'resources', 'exam_01_202406')
IMG_FOLDER = os.path.join(EXAM_FOLDER, 'teacher_images')
TEMPLATE_PATH = os.path.join(EXAM_FOLDER, 'template', 'exam_template.json')
# ====================

page_index = 1
image = None
scaled_image = None
question_regions = []
drawing = False
start_point = (-1, -1)
current_mouse_pos = None

# ✅ 支持中文路径的图像读取
def safe_imread(path):
    with open(path, 'rb') as f:
        data = f.read()
    img_array = np.asarray(bytearray(data), dtype=np.uint8)
    return cv2.imdecode(img_array, cv2.IMREAD_COLOR)

# 获取所有图像路径
def get_all_image_paths():
    return sorted([
        os.path.join(IMG_FOLDER, f)
        for f in os.listdir(IMG_FOLDER)
        if f.lower().endswith(('.jpg', '.png'))
    ])

image_paths = get_all_image_paths()

# 弹窗输入题号（无需题型）
def get_question_id():
    root = tk.Tk()
    root.withdraw()
    qid = simpledialog.askstring("题号", "请输入题号（如 Q1）")
    root.destroy()
    return qid

# 加载图像并生成缩放图
def load_image(index):
    global image, scaled_image
    path = image_paths[index - 1]
    image = safe_imread(path)
    if image is None:
        raise FileNotFoundError(f"❌ 图像读取失败：{path}")
    h, w = image.shape[:2]
    scaled_image = cv2.resize(image, (int(w * SCALE), int(h * SCALE)))
    print(f"🖼️ 当前页面：第 {index} 页 - {os.path.basename(path)}")

# 鼠标拖动框选逻辑
def mouse_callback(event, x, y, flags, param):
    global drawing, start_point, current_mouse_pos

    if event == cv2.EVENT_LBUTTONDOWN:
        drawing = True
        start_point = (x, y)
        current_mouse_pos = (x, y)

    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        current_mouse_pos = (x, y)

    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        end_point = (x, y)
        current_mouse_pos = None

        x1, y1 = start_point
        x2, y2 = end_point
        x_min, y_min = min(x1, x2), min(y1, y2)
        w, h = abs(x2 - x1), abs(y2 - y1)

        # 坐标还原为原图尺寸
        x_orig = int(x_min / SCALE)
        y_orig = int(y_min / SCALE)
        w_orig = int(w / SCALE)
        h_orig = int(h / SCALE)

        qid = get_question_id()
        if qid:
            region = {
                "question_id": qid,
                "question_type": "",  # 后续由大模型推断
                "page_index": page_index,
                "x": x_orig,
                "y": y_orig,
                "width": w_orig,
                "height": h_orig
            }
            question_regions.append(region)
            print(f"✅ 已添加题目区域：{region}")

# 保存模板为固定文件名，自动覆盖
def save_template():
    os.makedirs(os.path.dirname(TEMPLATE_PATH), exist_ok=True)
    template = {
        "template_id": "exam_fixed_template",
        "template_name": "初一期末数学试卷",
        "create_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "question_regions": question_regions
    }
    with open(TEMPLATE_PATH, 'w', encoding='utf-8') as f:
        json.dump(template, f, ensure_ascii=False, indent=4)
    print(f"\n💾 模板已保存并覆盖：{TEMPLATE_PATH}")
    print(f"📌 当前共标注 {len(question_regions)} 个题目区域")

# ========== 主程序入口 ==========
if __name__ == '__main__':
    print("📐 框选题目区域工具已启动")
    print("🔁 使用 A/D 翻页，鼠标框选后输入题号，S 保存，ESC 退出")

    load_image(page_index)
    cv2.namedWindow("Region Annotator")
    cv2.setMouseCallback("Region Annotator", mouse_callback)

    while True:
        display = scaled_image.copy()
        if drawing and current_mouse_pos:
            cv2.rectangle(display, start_point, current_mouse_pos, (0, 255, 0), 2)

        cv2.imshow("Region Annotator", display)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('s'):
            save_template()
        elif key == 27:  # ESC
            break
        elif key == ord('a') and page_index > 1:
            page_index -= 1
            load_image(page_index)
        elif key == ord('d') and page_index < len(image_paths):
            page_index += 1
            load_image(page_index)

    cv2.destroyAllWindows()
