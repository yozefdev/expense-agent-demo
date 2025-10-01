"""
経費ルール取得ツールのテスト
"""

import pytest
from pathlib import Path
from unittest.mock import patch, mock_open
from src.tools.rules import get_expense_rules


class TestGetExpenseRules:
    """get_expense_rules関数のテスト"""

    @patch("src.tools.rules.settings.PROJECT_ROOT", Path("/fake/root"))
    def test_file_not_found(self):
        """ルールファイルが存在しない場合、エラーを返す"""
        result = get_expense_rules()

        assert result.startswith("エラー")
        assert "ファイルが見つかりません" in result

    @patch("src.tools.rules.settings.PROJECT_ROOT")
    @patch("builtins.open", mock_open(read_data=""))
    def test_empty_file(self, mock_root):
        """ルールファイルが空の場合、エラーを返す"""
        # ファイルが存在するように設定
        fake_path = Path("/fake/root")
        mock_root.return_value = fake_path

        with patch.object(Path, "exists", return_value=True):
            result = get_expense_rules()

            assert result.startswith("エラー")
            assert "空です" in result

    @patch("src.tools.rules.settings.PROJECT_ROOT")
    def test_unicode_decode_error(self, mock_root):
        """文字コードエラーが発生した場合、エラーを返す"""
        fake_path = Path("/fake/root")
        mock_root.return_value = fake_path

        with patch.object(Path, "exists", return_value=True):
            with patch(
                "builtins.open",
                side_effect=UnicodeDecodeError("utf-8", b"", 0, 1, "test"),
            ):
                result = get_expense_rules()

                assert result.startswith("エラー")
                assert "文字コードが不正です" in result

    @patch("src.tools.rules.settings.PROJECT_ROOT")
    def test_io_error(self, mock_root):
        """IOエラーが発生した場合、エラーを返す"""
        fake_path = Path("/fake/root")
        mock_root.return_value = fake_path

        with patch.object(Path, "exists", return_value=True):
            with patch("builtins.open", side_effect=IOError("Permission denied")):
                result = get_expense_rules()

                assert result.startswith("エラー")
                assert "読み込みに失敗しました" in result

    @patch("src.tools.rules.settings.PROJECT_ROOT")
    @patch(
        "builtins.open",
        mock_open(
            read_data="""
【経費精算ルール】

■ 1. 交通費
- 上限金額: 50,000円/件
- 対象: 電車、バス、タクシー
- 申請期限: 30日以内

■ 2. 会議費
- 上限金額: 30,000円/件
- 対象: カフェ、会議室レンタル
- 申請期限: 30日以内
    """
        ),
    )
    def test_successful_read(self, mock_root):
        """正常にルールファイルを読み込める場合"""
        fake_path = Path("/fake/root")
        mock_root.return_value = fake_path

        with patch.object(Path, "exists", return_value=True):
            result = get_expense_rules()

            assert not result.startswith("エラー")
            assert "経費精算ルール" in result
            assert "交通費" in result
            assert "会議費" in result
            assert "50,000円" in result

    @patch("src.tools.rules.settings.PROJECT_ROOT")
    @patch("builtins.open", mock_open(read_data="テストルール"))
    def test_query_parameter_removed(self, mock_root):
        """queryパラメータは削除されました"""
        fake_path = Path("/fake/root")
        mock_root.return_value = fake_path

        with patch.object(Path, "exists", return_value=True):
            result = get_expense_rules()

            assert not result.startswith("エラー")
            assert result == "テストルール"
