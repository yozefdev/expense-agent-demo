"""
経費ルール取得ツール

テキストファイルから経費ルールを読み込みます。
"""

from pathlib import Path
from src.config import settings


def get_expense_rules() -> str:
    """
    経費精算ルールを取得

    Returns:
        経費ルールのテキスト
    """
    try:
        rules_path = settings.PROJECT_ROOT / "docs" / "経費精算ルール.txt"

        if not rules_path.exists():
            return "エラー: 経費ルールファイルが見つかりません。docsディレクトリに「経費精算ルール.txt」を作成してください。"

        try:
            with open(rules_path, "r", encoding="utf-8") as f:
                rules_text = f.read()

            if not rules_text.strip():
                return "エラー: 経費ルールファイルが空です。"

            return rules_text

        except UnicodeDecodeError as e:
            return f"エラー: ファイルの文字コードが不正です: {str(e)}"
        except IOError as e:
            return f"エラー: ファイルの読み込みに失敗しました: {str(e)}"

    except Exception as e:
        return f"エラー: 予期しないエラーが発生しました: {str(e)}"
