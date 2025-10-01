"""
レシートPDF読み取りツール

Gemini Vision APIを使用してPDFから情報を抽出します。
デモプロジェクトのため、最小限のシンプルな実装です。
"""

import google.generativeai as genai
from PIL import Image
import pdf2image
from pathlib import Path
from typing import Dict, Any
import json

from src.config import settings


def read_receipt_pdf(pdf_path: str) -> Dict[str, Any]:
    """
    PDFからレシート情報を抽出する

    Args:
        pdf_path: PDFファイルのパス

    Returns:
        抽出されたレシート情報（辞書形式）
        {
            "store_name": str,
            "date": str (YYYY-MM-DD),
            "amount": int,
            "items": list,
            "payment_method": str,
            "error": str (エラー時のみ)
        }
    """
    try:
        # ファイルの存在確認
        pdf_file = Path(pdf_path)
        if not pdf_file.exists():
            return {
                "error": f"PDFファイルが見つかりません: {pdf_path}",
                "store_name": None,
                "date": None,
                "amount": None,
                "items": [],
                "payment_method": None,
            }

        # PDFを画像に変換（最初のページのみ）
        try:
            images = pdf2image.convert_from_path(pdf_path)
            if not images:
                return {
                    "error": "PDFから画像を抽出できませんでした",
                    "store_name": None,
                    "date": None,
                    "amount": None,
                    "items": [],
                    "payment_method": None,
                }
            first_page = images[0]
        except Exception as e:
            return {
                "error": f"PDF変換エラー: {str(e)}",
                "store_name": None,
                "date": None,
                "amount": None,
                "items": [],
                "payment_method": None,
            }

        # Gemini APIを設定
        genai.configure(api_key=settings.GOOGLE_API_KEY)

        # レシート情報抽出用のプロンプト
        prompt = """
このレシートPDFから以下の情報をJSON形式で抽出してください:
- store_name: 店舗名
- date: 日付（YYYY-MM-DD形式）
- amount: 合計金額（数値のみ、円）
- items: 購入品目のリスト
- payment_method: 支払い方法

文字が不鮮明な場合や情報が見つからない場合は、該当項目にnullを設定してください。

必ずJSON形式のみで返答してください。他の説明文は不要です。
"""

        # Gemini Vision APIで解析
        try:
            model = genai.GenerativeModel("gemini-2.0-flash-exp")
            response = model.generate_content([first_page, prompt])
        except Exception as e:
            return {
                "error": f"Gemini API呼び出しエラー: {str(e)}",
                "store_name": None,
                "date": None,
                "amount": None,
                "items": [],
                "payment_method": None,
            }

        # レスポンスからJSONを抽出
        response_text = response.text.strip()

        # ```json ``` のマークダウンブロックを削除
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]

        response_text = response_text.strip()

        # JSONをパース
        try:
            receipt_data = json.loads(response_text)
            return receipt_data
        except json.JSONDecodeError as e:
            return {
                "error": f"JSON解析エラー: {str(e)}。レスポンス: {response_text[:100]}",
                "store_name": None,
                "date": None,
                "amount": None,
                "items": [],
                "payment_method": None,
            }

    except Exception as e:
        # 予期しないエラー
        return {
            "error": f"予期しないエラー: {str(e)}",
            "store_name": None,
            "date": None,
            "amount": None,
            "items": [],
            "payment_method": None,
        }


if __name__ == "__main__":
    # テスト実行
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m src.tools.read_receipt <pdf_path>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    result = read_receipt_pdf(pdf_path)

    print("\n=== 抽出結果 ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))
