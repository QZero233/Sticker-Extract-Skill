#!/usr/bin/env python3
"""
Extract Sticker - 从截图中提取表情包

功能：
  1. 找到包含非白色像素的最小矩形（矩形外部全是白色），并裁剪
  2. 可选：将白色背景变为透明

用法：
  python3 extract_sticker.py --input <input_path> --output <output_path> [--transparent] [--threshold 240]

示例：
  # 仅裁剪
  python3 extract_sticker.py -i screenshot.png -o sticker.png
  # 裁剪并透明化
  python3 extract_sticker.py -i screenshot.png -o sticker.png --transparent
  # 自定义阈值
  python3 extract_sticker.py -i screenshot.png -o sticker.png --threshold 230
"""

import argparse
import sys
from PIL import Image
import numpy as np


def find_content_bbox(img, threshold=240, min_density=30):
    """
    找到包含非白色像素的最小矩形。
    
    参数:
        img: PIL Image对象 (RGB或RGBA)
        threshold: 白色阈值，RGB都大于此值视为白色
        min_density: 最小密度，一行/列中非白色像素超过此值才视为有内容
    
    返回:
        (x_min, y_min, x_max, y_max) 矩形边界
    """
    # 确保是RGB模式
    if img.mode == 'RGBA':
        arr = np.array(img)
        # 处理RGBA：如果alpha接近0也视为白色（透明像素视为白色）
        rgb = arr[:, :, :3]
        alpha = arr[:, :, 3]
        # 透明像素视为白色
        mask = np.logical_and(np.any(rgb < threshold, axis=2), alpha > 30)
    else:
        img_rgb = img.convert('RGB')
        arr = np.array(img_rgb)
        mask = np.any(arr < threshold, axis=2)

    # 计算行和列的非白色像素密度
    row_density = np.sum(mask, axis=1)
    col_density = np.sum(mask, axis=0)

    # 找到内容区域（密度超过阈值的行列）
    content_rows = row_density > min_density
    content_cols = col_density > min_density

    if not np.any(content_rows) or not np.any(content_cols):
        # 降级：使用更低密度阈值
        content_rows = row_density > 5
        content_cols = col_density > 5

    if not np.any(content_rows) or not np.any(content_cols):
        raise ValueError("未在图片中找到任何非白色内容")

    y_min = int(np.where(content_rows)[0][0])
    y_max = int(np.where(content_rows)[0][-1] + 1)
    x_min = int(np.where(content_cols)[0][0])
    x_max = int(np.where(content_cols)[0][-1] + 1)

    # 加2像素边距防止边缘过紧
    margin = 2
    y_min = max(0, y_min - margin)
    y_max = min(img.height, y_max + margin)
    x_min = max(0, x_min - margin)
    x_max = min(img.width, x_max + margin)

    return (x_min, y_min, x_max, y_max)


def make_white_transparent(img, threshold=240):
    """
    将图片中的白色像素变为透明。
    
    参数:
        img: PIL Image对象
        threshold: 白色阈值
    
    返回:
        带透明通道的PIL Image对象
    """
    img = img.convert('RGBA')
    arr = np.array(img)
    
    # 找出白色像素（RGB都大于阈值）
    white_mask = np.all(arr[:, :, :3] >= threshold, axis=2)
    # 白色像素的alpha设为0（透明）
    arr[white_mask, 3] = 0
    
    return Image.fromarray(arr)


def extract_sticker(input_path, output_path, transparent=False, threshold=240):
    """
    提取表情包的主流程。
    
    参数:
        input_path: 输入图片路径
        output_path: 输出图片路径
        transparent: 是否透明化白色背景
        threshold: 白色阈值
    """
    # 1. 读取图片
    img = Image.open(input_path)
    original_size = img.size
    print(f"读取图片: {input_path} ({img.size}), 模式: {img.mode}")

    # 2. 找到最小矩形并裁剪
    bbox = find_content_bbox(img, threshold=threshold)
    cropped = img.crop(bbox)
    print(f"裁剪区域: x=[{bbox[0]},{bbox[2]}], y=[{bbox[1]},{bbox[3]}]")
    print(f"裁剪后尺寸: {cropped.size}")

    result = cropped

    # 3. 可选：透明化白色背景
    if transparent:
        result = make_white_transparent(result, threshold=threshold)
        print("已完成白色背景透明化")

    # 4. 保存
    result.save(output_path)
    print(f"保存到: {output_path}")
    print("完成！")


def main():
    parser = argparse.ArgumentParser(
        description="从截图中提取表情包 - 裁剪白色边距并可选透明化"
    )
    parser.add_argument("-i", "--input", required=True,
                        help="输入图片路径")
    parser.add_argument("-o", "--output", required=True,
                        help="输出图片路径（建议使用.png扩展名以支持透明通道）")
    parser.add_argument("-t", "--transparent", action="store_true",
                        help="将白色背景变为透明（默认不开启）")
    parser.add_argument("--threshold", type=int, default=240,
                        help="白色阈值，0-255，越大越严格，默认240")

    args = parser.parse_args()

    try:
        extract_sticker(
            input_path=args.input,
            output_path=args.output,
            transparent=args.transparent,
            threshold=args.threshold
        )
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
