#!/usr/bin/env python3
"""蚂蚁森林自动收能量 - iPhone 镜像版

使用方法：
1. 打开 iPhone 镜像，进入蚂蚁森林好友页面
2. 运行: python3 antforest.py [最大轮数]

零配置，通过颜色识别按钮，适配任意屏幕分辨率和窗口位置。

依赖：
- cliclick (brew install cliclick)
- opencv-python-headless, numpy
"""

import subprocess
import time
import sys
import os
import cv2
import numpy as np

# 按钮颜色范围 (HSV)
# 一键收: 黄色按钮
YELLOW_LOW = np.array([20, 100, 200])
YELLOW_HIGH = np.array([35, 255, 255])
# 找能量: 橙色按钮
ORANGE_LOW = np.array([10, 120, 200])
ORANGE_HIGH = np.array([22, 255, 255])

# 按钮形状过滤
MIN_AREA = 3000         # 最小像素面积
MAX_AREA = 25000        # 最大像素面积（排除大色块）
MIN_ASPECT_RATIO = 1.8  # 最小宽高比
MAX_ASPECT_RATIO = 4.0  # 最大宽高比（排除长条）


def get_retina_scale():
    """获取 Retina 缩放比例"""
    try:
        subprocess.run(["screencapture", "-x", "/tmp/_af_scale.png"],
                       check=True, capture_output=True)
        img = cv2.imread("/tmp/_af_scale.png")
        pixel_w = img.shape[1]
        os.remove("/tmp/_af_scale.png")

        result = subprocess.check_output(
            ["osascript", "-e",
             'tell application "Finder" to get bounds of window of desktop'],
            text=True, stderr=subprocess.DEVNULL
        ).strip()
        logical_w = int(result.split(",")[2].strip())
        return pixel_w / logical_w
    except Exception:
        return 2.0


def screenshot(path="/tmp/antforest_screen.png"):
    """截取全屏"""
    subprocess.run(["screencapture", "-x", path],
                   check=True, capture_output=True)
    return path


def find_all_by_color(screen_path, color_low, color_high):
    """查找所有符合颜色+形状的候选区域，返回 [(pixel_x, pixel_y, area), ...]"""
    img = cv2.imread(screen_path)
    if img is None:
        return []

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, color_low, color_high)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)

    results = []
    for c in contours:
        area = cv2.contourArea(c)
        if area < MIN_AREA or area > MAX_AREA:
            continue
        x, y, w, h = cv2.boundingRect(c)
        aspect = w / h if h > 0 else 0
        if aspect < MIN_ASPECT_RATIO or aspect > MAX_ASPECT_RATIO:
            continue
        results.append((x + w // 2, y + h // 2, area))

    return results


def find_buttons(screen_path):
    """找一键收和找能量按钮，利用相对位置过滤误检。

    约束：
    - 找能量(橙色)在一键收(黄色)的右下方
    - 一键收水平居中，找能量靠右
    返回 (collect_pos, find_pos)，各为 (px, py, area) 或 None
    """
    oranges = find_all_by_color(screen_path, ORANGE_LOW, ORANGE_HIGH)
    yellows = find_all_by_color(screen_path, YELLOW_LOW, YELLOW_HIGH)

    # 找能量：取最靠右的橙色候选（靠屏幕右边缘）
    find_pos = max(oranges, key=lambda r: r[0]) if oranges else None

    # 找能量在 iPhone 屏幕 ~90% 位置，一键收在 ~50% 位置
    # 所以 collect_x / find_x ≈ 50/90 ≈ 0.56，加余量取 0.65
    collect_pos = None
    for y_candidate in yellows:
        if find_pos:
            # 一键收必须在找能量上方（y 更小）
            if y_candidate[1] >= find_pos[1]:
                continue
            # 一键收 x 不超过找能量 x 的 65%（50%/90% + 余量）
            if y_candidate[0] >= find_pos[0] * 0.65:
                continue
        collect_pos = y_candidate
        break

    return collect_pos, find_pos


def click(pixel_x, pixel_y, scale):
    """像素坐标转逻辑坐标并点击"""
    lx = int(pixel_x / scale)
    ly = int(pixel_y / scale)
    subprocess.run(["cliclick", f"c:{lx},{ly}"],
                   check=True, capture_output=True)
    return lx, ly


def main():
    max_rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 50

    scale = get_retina_scale()
    print(f"蚂蚁森林自动收能量（最多 {max_rounds} 轮）")
    print(f"  屏幕缩放: {scale}x | 按 Ctrl+C 停止\n")

    total = 0

    # 先激活 iPhone 镜像窗口，避免第一次点击只获取焦点而未传递
    subprocess.run(["open", "-a", "iPhone Mirroring"], capture_output=True)
    time.sleep(1)
    print("已激活 iPhone 镜像窗口\n")

    # 第一轮用颜色检测定位，成功后锁定坐标盲点
    locked_collect = None  # 锁定的一键收像素坐标 (px, py)
    locked_find = None     # 锁定的找能量像素坐标 (px, py)

    # 第一轮：颜色检测定位
    print("第一轮：颜色检测定位...")
    screen = screenshot()
    collect_pos, find_pos = find_buttons(screen)

    if not find_pos:
        print("未找到[找能量]按钮，请确认在蚂蚁森林好友页面")
        return

    locked_find = (find_pos[0], find_pos[1])

    if collect_pos:
        locked_collect = (collect_pos[0], collect_pos[1])
    else:
        # 根据找能量位置推算一键收位置
        # 一键收在 iPhone 屏幕水平 ~50%，找能量在 ~90%
        # 一键收 y 在找能量上方约 15% 的 iPhone 屏幕高度
        est_x = int(locked_find[0] * 0.56)  # 50%/90% ≈ 0.56
        est_y = locked_find[1] - int(locked_find[1] * 0.08)
        locked_collect = (est_x, est_y)
        print(f"[ 1] 无一键收，推算坐标: {locked_collect}")

    click(locked_collect[0], locked_collect[1], scale)
    lx, ly = int(locked_collect[0] / scale), int(locked_collect[1] / scale)
    print(f"[ 1] 一键收 ({lx},{ly})")
    time.sleep(3)

    click(locked_find[0], locked_find[1], scale)
    lx, ly = int(locked_find[0] / scale), int(locked_find[1] / scale)
    print(f"[ 1] 找能量 ({lx},{ly})")
    time.sleep(2)

    print(f"\n坐标已锁定：一键收={locked_collect} 找能量={locked_find}")
    print(f"后续轮次将使用固定坐标，不再截屏检测\n")

    # 后续轮次：盲点锁定坐标
    for i in range(2, max_rounds + 1):
        if locked_collect:
            click(locked_collect[0], locked_collect[1], scale)
            time.sleep(3)
        else:
            time.sleep(0.5)

        click(locked_find[0], locked_find[1], scale)
        total += 1
        print(f"[{i:2d}] done")
        time.sleep(2)

    print(f"\n达到 {max_rounds} 轮上限，共收取 {total} 个好友")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n手动停止")
