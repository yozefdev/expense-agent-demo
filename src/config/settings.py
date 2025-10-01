"""
設定管理モジュール

環境変数から設定を読み込みます。
デモプロジェクトのため、最小限のシンプルな実装です。
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()

# Gemini API Key
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")

# Google Sheets設定
EXPENSE_SHEET_ID = os.getenv("EXPENSE_SHEET_ID")

# メール設定
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")

# サービスアカウント
GOOGLE_SERVICE_ACCOUNT_PATH = os.getenv(
    "GOOGLE_SERVICE_ACCOUNT_PATH", "service_account.json"
)

# プロジェクトルートディレクトリ
PROJECT_ROOT = Path(__file__).parent.parent.parent
