#!/usr/bin/env python3
"""
経費精算エージェント - メインエントリーポイント

Google DriveのファイルIDを受け取り、経費精算処理を実行します。

Usage:
    python main.py <file_id>

Example:
    python main.py 1a2b3c4d5e6f7g8h9i0j
"""

import sys
import shutil
from pathlib import Path
from typing import Dict, Any, Optional

from src.utils.drive_client import DriveClient
from src.agent.expense_agent import ExpenseAgent
from src.config import settings


def validate_file_format(file_id: str) -> Dict[str, Any]:
    """
    ファイル形式の検証

    Args:
        file_id: Google DriveのファイルID

    Returns:
        検証結果の辞書 {"valid": bool, "error": str (optional)}
    """
    try:
        drive_client = DriveClient()

        # ファイルメタデータを取得
        metadata = drive_client.get_file_metadata(file_id)
        if not metadata:
            return {"valid": False, "error": "ファイルメタデータの取得に失敗しました"}

        # PDF形式かチェック
        if not drive_client.is_pdf(file_id):
            mime_type = metadata.get("mimeType", "不明")
            return {
                "valid": False,
                "error": f"PDF形式ではありません（形式: {mime_type}）",
            }

        print(f"   ファイル名: {metadata.get('name', 'N/A')}")
        print(f"   形式: PDF")
        print(f"   サイズ: {int(metadata.get('size', 0)) / 1024:.1f} KB")

        return {"valid": True}

    except Exception as e:
        return {"valid": False, "error": f"ファイル形式検証エラー: {str(e)}"}


def get_owner_info(file_id: str) -> Optional[Dict[str, Any]]:
    """
    Drive APIでファイルのオーナー情報を取得

    Args:
        file_id: Google DriveのファイルID

    Returns:
        オーナー情報の辞書、または None
    """
    try:
        drive_client = DriveClient()
        metadata = drive_client.get_file_metadata(file_id)

        if metadata and "owners" in metadata and len(metadata["owners"]) > 0:
            owner = metadata["owners"][0]
            owner_info = {
                "email": owner.get("emailAddress", None),
                "name": owner.get("displayName", None),
                "photo_link": owner.get("photoLink", None),
            }
            print(f"✅ ファイルオーナーを特定しました")
            print(f"   - 名前: {owner_info.get('name', 'N/A')}")
            print(f"   - メール: {owner_info.get('email', 'N/A')}")
            return owner_info
        else:
            print("⚠️  オーナー情報を取得できませんでした")
            return None

    except Exception as e:
        print(f"❌ オーナー情報取得エラー: {e}")
        return None


def run_agent(
    file_id: str, file_path: str, owner_info: Optional[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    LangGraphエージェントを実行

    Args:
        file_id: Google DriveのファイルID
        file_path: PDFファイルのローカルパス
        owner_info: ファイルオーナー情報（Drive APIから取得）

    Returns:
        エージェント実行結果の辞書
    """
    print("\n⏳ LangGraphエージェントを実行中...")

    # オーナー情報からメールアドレスと名前を取得
    uploader_email = (
        owner_info.get("email", "unknown@example.com")
        if owner_info
        else "unknown@example.com"
    )
    uploader_name = (
        owner_info.get("name", "Unknown User") if owner_info else "Unknown User"
    )

    # エージェント初期化
    agent = ExpenseAgent()

    # エージェント実行
    result = agent.process(
        file_id=file_id,
        file_path=file_path,
        uploader_email=uploader_email,
        uploader_name=uploader_name,
    )

    return result


def main():
    """メイン処理"""
    print("=" * 60)
    print("経費精算エージェント - 自動処理システム")
    print("=" * 60)

    # コマンドライン引数チェック
    if len(sys.argv) < 2:
        print("\n❌ エラー: ファイルIDが指定されていません")
        print("\n使用方法:")
        print("  python main.py <file_id>")
        print("\n例:")
        print("  python main.py 1a2b3c4d5e6f7g8h9i0j")
        sys.exit(1)

    file_id = sys.argv[1]
    print(f"\n📄 処理対象ファイルID: {file_id}")

    # Step 1: ファイル形式検証
    print("\n" + "-" * 60)
    print("Step 1: ファイル形式検証")
    print("-" * 60)

    validation_result = validate_file_format(file_id)
    if not validation_result["valid"]:
        print(
            f"❌ ファイル形式検証失敗: {validation_result.get('error', '不明なエラー')}"
        )
        sys.exit(1)

    print("✅ ファイル形式検証: OK")

    # Step 2: ファイルオーナー情報の取得
    print("\n" + "-" * 60)
    print("Step 2: ファイルオーナー情報の取得 (Drive API)")
    print("-" * 60)

    owner_info = get_owner_info(file_id)
    if not owner_info:
        print("❌ エラー: ファイルオーナー情報を取得できませんでした")
        sys.exit(1)

    # Step 3: ファイルのダウンロード
    print("\n" + "-" * 60)
    print("Step 3: ファイルのダウンロード (Drive API)")
    print("-" * 60)

    # ダウンロード先パスを設定（tempディレクトリを使用）
    download_dir = Path("temp")
    download_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = download_dir / f"{file_id}.pdf"

    try:
        drive_client = DriveClient()
        success = drive_client.download_file(file_id, str(pdf_path))

        if not success:
            print("   ❌ ファイルのダウンロードに失敗しました")
            sys.exit(1)

    except Exception as e:
        print(f"   ❌ ダウンロードエラー: {e}")
        sys.exit(1)

    # Step 4: LangGraphエージェント実行
    print("\n" + "-" * 60)
    print("Step 4: LangGraphエージェント実行")
    print("-" * 60)

    try:
        result = run_agent(file_id, str(pdf_path), owner_info)

        # 結果表示
        print("\n" + "=" * 60)
        print("処理結果")
        print("=" * 60)

        if "error" in result and result["error"]:
            print(f"❌ エラー: {result['error']}")
        else:
            validation = result.get("validation_result", {})
            print(f"✅ 処理が完了しました")
            print(f"   - ステータス: {validation.get('status', 'N/A')}")
            print(f"   - カテゴリ: {validation.get('category', 'N/A')}")
            print(f"   - 理由: {validation.get('reason', 'N/A')}")
            print(f"   - 登録結果: {result.get('registration_result', 'N/A')}")
            print(f"   - 通知結果: {result.get('notification_result', 'N/A')}")

    except Exception as e:
        print(f"\n❌ エージェント実行エラー: {e}")
        import traceback

        traceback.print_exc()

    finally:
        # Step 5: クリーンアップ（tempディレクトリを削除）
        print("\n" + "-" * 60)
        print("Step 5: クリーンアップ")
        print("-" * 60)

        if download_dir.exists():
            try:
                shutil.rmtree(download_dir)
                print(f"✅ 一時ファイルを削除しました: {download_dir}")
            except Exception as e:
                print(f"⚠️  一時ファイル削除エラー: {e}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
