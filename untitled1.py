# -*- coding: utf-8 -*-
"""Untitled1.ipynb


Original file is located at
    https://colab.research.google.com/drive/12ekYLyYNJCWkdhk7pXEdJFkDNugQsOcu
"""

# --- 1. 必要なツールのインストール ---
!pip install -q -U fpdf2 google-generativeai opencv-python
!apt-get -y install fonts-ipafont-gothic

import google.generativeai as genai
import cv2
import os
import re
import time
from fpdf import FPDF

# --- 2. 【自動設定済み】 ---
API_KEY = "AIzaSyAI3CQbFL0-j8cHy4xETlbfvjeHtIJLRjI"
VIDEO_PATH = "MAH02192(1).MP4"
# ---------------------------

genai.configure(api_key=API_KEY)

def extract_frame(video_path, timestamp_str, output_path):
    match = re.search(r'(\d+):(\d+)', timestamp_str)
    if not match: return False
    seconds = int(match.group(1)) * 60 + int(match.group(2))
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.set(cv2.CAP_PROP_POS_FRAMES, seconds * fps)
    ret, frame = cap.read()
    if ret:
        cv2.imwrite(output_path, frame)
    cap.release()
    return ret

def make_manual():
    print("🚀 処理を開始します。まずは動画をアップロード中...")

    if not os.path.exists(VIDEO_PATH):
        print(f"❌ エラー: '{VIDEO_PATH}' が見つかりません。")
        return

    # 動画をアップロード
    video_file = genai.upload_file(path=VIDEO_PATH)

    print("AIが動画を解析できる状態になるまで待機しています...")
    while video_file.state.name == "PROCESSING":
        time.sleep(10)
        video_file = genai.get_file(video_file.name)

    # 【最重要】使用可能なモデルを自動検出
    available_models = [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
    target_model = ""
    for m in ["models/gemini-1.5-flash", "models/gemini-1.5-flash-8b", "models/gemini-1.5-pro"]:
        if m in available_models:
            target_model = m
            break

    if not target_model:
        target_model = available_models[0] # 見つからなければ最初の一つを使用

    print(f"✅ 使用モデル決定: {target_model}")
    model = genai.GenerativeModel(target_model)

    prompt = """
    動画の音声と映像から、初心者のための手順書を作成してください。
    重要だと思われるシーンをAIが判断して抽出してください。
    必ず以下の形式で出力してください：
    【Step】 MM:SS
    要約: [作業内容の要約]
    詳細: [コツや注意点などの補足]
    """

    print("🤖 内容を分析中...")
    time.sleep(5) # 制限エラー対策
    response = model.generate_content([video_file, prompt])
    text = response.text
    print("\n--- AIの要約結果 ---\n", text)

    # PDF作成
    pdf = FPDF()
    font_path = '/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf'
    pdf.add_font('IPAexGothic', '', font_path)

    print("\n📄 画像を抽出し、PDFを作成しています...")
    lines = text.split('\n')
    step_num = 1

    for i, line in enumerate(lines):
        if "【Step】" in line:
            time_match = re.search(r'\d+:\d+', line)
            if time_match:
                time_str = time_match.group()
                img_name = f"step_{step_num}.jpg"

                if extract_frame(VIDEO_PATH, time_str, img_name):
                    pdf.add_page()
                    pdf.set_font('IPAexGothic', size=16)
                    pdf.cell(0, 10, txt=f"手順 {step_num} ({time_str})", ln=True)

                    pdf.set_font('IPAexGothic', size=11)
                    content = ""
                    for j in range(1, 4):
                        if i+j < len(lines):
                            content += lines[i+j] + "\n"

                    pdf.multi_cell(0, 8, txt=content)
                    pdf.image(img_name, x=10, y=pdf.get_y()+5, w=170)
                    step_num += 1

    final_name = "visual_manual_final.pdf"
    pdf.output(final_name)
    print(f"\n✨ 成功しました！ 左側のフォルダから '{final_name}' をダウンロードしてください！")

if __name__ == "__main__":
    make_manual()