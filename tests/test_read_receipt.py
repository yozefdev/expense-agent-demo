"""
レシート読み取りツールのテスト
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from src.tools.read_receipt import read_receipt_pdf


class TestReadReceiptPdf:
    """read_receipt_pdf関数のテスト"""

    def test_file_not_found(self):
        """存在しないファイルを指定した場合、エラーを返す"""
        result = read_receipt_pdf("nonexistent.pdf")

        assert "error" in result
        assert "PDFファイルが見つかりません" in result["error"]
        assert result["store_name"] is None
        assert result["amount"] is None

    @patch("src.tools.read_receipt.pdf2image.convert_from_path")
    def test_pdf_conversion_error(self, mock_convert):
        """PDF変換エラーが発生した場合、エラーを返す"""
        # テスト用の一時ファイルを作成
        test_pdf = Path("test_temp.pdf")
        test_pdf.touch()

        try:
            # PDF変換でエラーを発生させる
            mock_convert.side_effect = Exception("Poppler not found")

            result = read_receipt_pdf(str(test_pdf))

            assert "error" in result
            assert "PDF変換エラー" in result["error"]
            assert result["store_name"] is None
        finally:
            test_pdf.unlink()

    @patch("src.tools.read_receipt.pdf2image.convert_from_path")
    def test_pdf_no_images(self, mock_convert):
        """PDFから画像が抽出できない場合、エラーを返す"""
        test_pdf = Path("test_temp.pdf")
        test_pdf.touch()

        try:
            # 空のリストを返す
            mock_convert.return_value = []

            result = read_receipt_pdf(str(test_pdf))

            assert "error" in result
            assert "画像を抽出できませんでした" in result["error"]
        finally:
            test_pdf.unlink()

    @patch("src.tools.read_receipt.genai.GenerativeModel")
    @patch("src.tools.read_receipt.pdf2image.convert_from_path")
    def test_gemini_api_error(self, mock_convert, mock_model_class):
        """Gemini API呼び出しエラーが発生した場合、エラーを返す"""
        test_pdf = Path("test_temp.pdf")
        test_pdf.touch()

        try:
            # PDF変換は成功
            mock_image = Mock()
            mock_convert.return_value = [mock_image]

            # Gemini APIでエラーを発生させる
            mock_model = Mock()
            mock_model.generate_content.side_effect = Exception("API key not valid")
            mock_model_class.return_value = mock_model

            result = read_receipt_pdf(str(test_pdf))

            assert "error" in result
            assert "Gemini API呼び出しエラー" in result["error"]
        finally:
            test_pdf.unlink()

    @patch("src.tools.read_receipt.genai.GenerativeModel")
    @patch("src.tools.read_receipt.pdf2image.convert_from_path")
    def test_json_parse_error(self, mock_convert, mock_model_class):
        """JSONパースエラーが発生した場合、エラーを返す"""
        test_pdf = Path("test_temp.pdf")
        test_pdf.touch()

        try:
            # PDF変換は成功
            mock_image = Mock()
            mock_convert.return_value = [mock_image]

            # Gemini APIは不正なJSONを返す
            mock_response = Mock()
            mock_response.text = "これは不正なJSON"
            mock_model = Mock()
            mock_model.generate_content.return_value = mock_response
            mock_model_class.return_value = mock_model

            result = read_receipt_pdf(str(test_pdf))

            assert "error" in result
            assert "JSON解析エラー" in result["error"]
        finally:
            test_pdf.unlink()

    @patch("src.tools.read_receipt.genai.GenerativeModel")
    @patch("src.tools.read_receipt.pdf2image.convert_from_path")
    def test_successful_extraction(self, mock_convert, mock_model_class):
        """正常にレシート情報を抽出できる場合"""
        test_pdf = Path("test_temp.pdf")
        test_pdf.touch()

        try:
            # PDF変換は成功
            mock_image = Mock()
            mock_convert.return_value = [mock_image]

            # Gemini APIは正常なJSONを返す
            mock_response = Mock()
            mock_response.text = """
            {
                "store_name": "スターバックス",
                "date": "2025-09-15",
                "amount": 3500,
                "items": ["コーヒー", "サンドイッチ"],
                "payment_method": "クレジットカード"
            }
            """
            mock_model = Mock()
            mock_model.generate_content.return_value = mock_response
            mock_model_class.return_value = mock_model

            result = read_receipt_pdf(str(test_pdf))

            assert "error" not in result or result.get("error") is None
            assert result["store_name"] == "スターバックス"
            assert result["date"] == "2025-09-15"
            assert result["amount"] == 3500
            assert result["items"] == ["コーヒー", "サンドイッチ"]
            assert result["payment_method"] == "クレジットカード"
        finally:
            test_pdf.unlink()

    @patch("src.tools.read_receipt.genai.GenerativeModel")
    @patch("src.tools.read_receipt.pdf2image.convert_from_path")
    def test_json_with_markdown_markers(self, mock_convert, mock_model_class):
        """マークダウンコードブロックで囲まれたJSONを正しくパースできる"""
        test_pdf = Path("test_temp.pdf")
        test_pdf.touch()

        try:
            mock_image = Mock()
            mock_convert.return_value = [mock_image]

            # マークダウンブロックで囲まれたJSON
            mock_response = Mock()
            mock_response.text = """```json
            {
                "store_name": "テストストア",
                "date": "2025-09-20",
                "amount": 1000,
                "items": ["商品A"],
                "payment_method": "現金"
            }
            ```"""
            mock_model = Mock()
            mock_model.generate_content.return_value = mock_response
            mock_model_class.return_value = mock_model

            result = read_receipt_pdf(str(test_pdf))

            assert result["store_name"] == "テストストア"
            assert result["amount"] == 1000
        finally:
            test_pdf.unlink()
