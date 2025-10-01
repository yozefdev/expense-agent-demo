"""
経費登録ツール

Google Sheets APIを使用してスプレッドシートに経費データを登録
"""

import pandas as pd
from datetime import datetime
from google.oauth2 import service_account
import gspread
from gspread_dataframe import get_as_dataframe, set_with_dataframe

from src.config import settings


def register_expense(
    user_email: str,
    user_name: str,
    date: str,
    store: str,
    amount: int,
    category: str,
    status: str,
    reason: str,
    receipt_url: str = "",
) -> str:
    """
    経費を登録

    Args:
        user_email: 申請者のメールアドレス
        user_name: 申請者の氏名
        date: 経費日付
        store: 店舗名
        amount: 金額
        category: 経費区分
        status: ステータス（approved/pending）
        reason: 判定理由
        receipt_url: レシートPDFのURL

    Returns:
        登録結果
    """
    try:
        # 申請IDを生成
        application_id = f"EXP-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        application_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # スプレッドシートIDを設定から取得
        spreadsheet_id = settings.EXPENSE_SHEET_ID

        if not spreadsheet_id:
            # 環境変数が設定されていない場合は標準出力のみ
            print("\n" + "=" * 60)
            print("【経費登録】（環境変数EXPENSE_SHEET_IDが未設定のため標準出力のみ）")
            print("=" * 60)
            print(f"申請日時: {application_datetime}")
            print(f"申請者メール: {user_email}")
            print(f"申請者氏名: {user_name}")
            print(f"経費日付: {date}")
            print(f"店舗名: {store}")
            print(f"金額: {amount}円")
            print(f"経費区分: {category}")
            print(f"ステータス: {status}")
            print(f"判定理由: {reason}")
            print(f"レシートURL: {receipt_url}")
            print("=" * 60 + "\n")
            return f"経費を登録しました（ステータス: {status}）※標準出力のみ"

        # 認証情報を取得
        credentials = service_account.Credentials.from_service_account_file(
            settings.GOOGLE_SERVICE_ACCOUNT_PATH,
            scopes=["https://www.googleapis.com/auth/spreadsheets"],
        )

        # gspreadクライアントを使用してワークシートにアクセス
        gc = gspread.authorize(credentials)
        spreadsheet = gc.open_by_key(spreadsheet_id)
        worksheet = spreadsheet.worksheet("申請一覧")

        # 既存データをDataFrameとして読み込み（1行目をヘッダーとして使用）
        df = get_as_dataframe(worksheet, evaluate_formulas=True, header=0)
        # 空の行を削除
        df = df.dropna(how="all")

        # 新しい行のデータを作成（シートのカラム名に対応させる）
        new_row = {
            "申請日時": application_datetime,
            "申請者メール": user_email,
            "申請者氏名": user_name,
            "経費日付": date,
            "店舗名": store,
            "金額": amount,
            "経費区分": category,
            "ステータス": status,
            "判定理由": reason,
            "レシートURL": receipt_url,
            "処理日時": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

        # DataFrameに新しい行を追加
        new_df = pd.DataFrame([new_row])
        df = pd.concat([df, new_df], ignore_index=True)

        # DataFrameをスプレッドシートに書き込み
        set_with_dataframe(
            worksheet, df, include_index=False, include_column_header=True
        )

        print(f"\n✅ 経費をスプレッドシートに登録しました")
        print(f"   ステータス: {status}")
        print(f"   行番号: {len(df)}\n")

        return f"経費を登録しました（ステータス: {status}）"

    except Exception as e:
        error_message = f"経費登録エラー: {str(e)}"
        print(f"\n❌ {error_message}\n")
        return error_message
