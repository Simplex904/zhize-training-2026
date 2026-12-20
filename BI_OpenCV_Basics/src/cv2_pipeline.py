# -*- coding: utf-8 -*-
"""
OpenCV 基础图像处理与人脸局部模糊
==================================
包含两部分：
  1) 基础操作演示：读取、裁剪、亮度/对比度调整、全局高斯模糊
  2) 人脸检测 + 局部模糊：检测人脸框 -> 截取 ROI -> 高斯模糊 -> 写回原图

运行：python cv2_pipeline.py
输出：output/ 目录下的对比截图
"""

import os
import cv2
import numpy as np

# ---------- 路径配置 ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_PATH = os.path.join(BASE_DIR, "face_sample.jpg")
OUT_DIR = os.path.join(BASE_DIR, "output")

# 优先用 opencv 内置分类器，找不到则回退到工作区下载的 XML
CASCADE_PATH = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
if not os.path.exists(CASCADE_PATH):
    CASCADE_PATH = os.path.join(BASE_DIR, "haarcascade_frontalface_default.xml")

os.makedirs(OUT_DIR, exist_ok=True)


def bgr_to_rgb(img):
    """OpenCV 读进来是 BGR，matplotlib 显示要转成 RGB。"""
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def save_figure(title, images, filenames, rows=None):
    """把多张图并排画成一行并保存为对比截图。"""
    import matplotlib.pyplot as plt

    n = len(images)
    rows = rows or 1
    cols = (n + rows - 1) // rows
    fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 4 * rows))
    axes = np.atleast_1d(axes).ravel()
    for ax, img, name in zip(axes, images, filenames):
        ax.imshow(img, cmap="gray" if img.ndim == 2 else None)
        ax.set_title(name, fontsize=11)
        ax.axis("off")
    for ax in axes[n:]:
        ax.axis("off")
    fig.suptitle(title, fontsize=14)
    fig.tight_layout()
    out = os.path.join(OUT_DIR, "compare_" + title + ".png")
    fig.savefig(out, dpi=120)
    plt.close(fig)
    print("[saved]", out)
    return out


# ============================================================
# 第一部分：基础操作演示
# ============================================================
def basic_operations(img):
    h, w = img.shape[:2]

    # 1) 裁剪：img[y:y+h, x:x+w] —— 先行后列
    crop = img[80:420, 120:420].copy()

    # 2) 亮度与对比度：new = alpha * img + beta
    #    alpha 控对比度(>1 增强)，beta 控亮度(>0 变亮)
    bright_contrast = cv2.convertScaleAbs(img, alpha=1.5, beta=40)

    # 3) 全局高斯模糊：核尺寸必须是奇数，(15,15) 越大越模糊
    global_blur = cv2.GaussianBlur(img, (15, 15), 0)

    save_figure(
        "basic_ops",
        [bgr_to_rgb(img), bgr_to_rgb(crop), bgr_to_rgb(bright_contrast), bgr_to_rgb(global_blur)],
        ["original", "crop", "bright_contrast", "global_blur"],
    )
    return crop, bright_contrast, global_blur


# ============================================================
# 第二部分：人脸检测 + 局部模糊
# ============================================================
def face_blur(img):
    result = img.copy()

    # 1) 转灰度：级联分类器只吃单通道灰度图
    gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)

    # 2) 加载分类器，检测人脸框，返回 [(x, y, w, h), ...]
    detector = cv2.CascadeClassifier(CASCADE_PATH)
    faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    print("[info] faces detected:", len(faces), faces.tolist())

    annotated = result.copy()
    for (x, y, w, h) in faces:
        # 3) 截取 ROI：逗号前是行(y)，逗号后是列(x)
        roi = result[y:y + h, x:x + w]

        # 4) 对 ROI 做高斯模糊，再用奇数大核保证明显效果
        blurred = cv2.GaussianBlur(roi, (99, 99), 0)

        # 5) 写回原图：切片是视图，赋值即原地覆盖
        result[y:y + h, x:x + w] = blurred

        # 在原图上画检测框，便于对比（仅用于标注图）
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 0, 255), 2)

    save_figure(
        "face_blur",
        [bgr_to_rgb(annotated), bgr_to_rgb(result)],
        ["detected_boxes", "faces_blurred"],
    )
    cv2.imwrite(os.path.join(OUT_DIR, "face_blur_result.jpg"), result)
    return result, faces


def main():
    img = cv2.imread(IMG_PATH)
    if img is None:
        raise FileNotFoundError("找不到图片：" + IMG_PATH)
    print("[info] image shape (H, W, C):", img.shape)

    basic_operations(img)
    face_blur(img)
    print("[done] 所有对比截图已保存到:", OUT_DIR)


if __name__ == "__main__":
    main()
