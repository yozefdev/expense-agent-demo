"""
Google Drive APIクライアント

ファイルのダウンロードやメタデータ取得を行います。
"""

import os
import io
from typing import Optional, Dict, Any
from pathlib import Path
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload


class DriveClient:
    """Google Drive APIクライアント"""

    def __init__(self, credentials_path: str = None):
        """
        初期化

        Args:
            credentials_path: サービスアカウント認証情報のパス
        """
        if credentials_path is None:
            credentials_path = os.getenv(
                "GOOGLE_SERVICE_ACCOUNT_PATH", "service_account.json"
            )

        # サービスアカウント認証情報を読み込み
        self.credentials = service_account.Credentials.from_service_account_file(
            credentials_path,
            scopes=[
                "https://www.googleapis.com/auth/drive.readonly",
                "https://www.googleapis.com/auth/drive.metadata.readonly",
            ],
        )

        # Drive APIサービスを構築
        self.service = build("drive", "v3", credentials=self.credentials)

    def get_file_metadata(self, file_id: str) -> Optional[Dict[str, Any]]:
        """
        ファイルのメタデータを取得

        Args:
            file_id: ファイルID

        Returns:
            ファイルメタデータの辞書、エラー時はNone
        """
        try:
            file = (
                self.service.files()
                .get(fileId=file_id, fields="id,name,mimeType,size,createdTime,owners")
                .execute()
            )
            return file
        except Exception as e:
            print(f"ファイルメタデータ取得エラー: {e}")
            return None

    def download_file(self, file_id: str, output_path: str) -> bool:
        """
        ファイルをダウンロード

        Args:
            file_id: ダウンロードするファイルのID
            output_path: 保存先のパス

        Returns:
            成功時True、失敗時False
        """
        try:
            # ファイルメタデータを取得
            metadata = self.get_file_metadata(file_id)
            if not metadata:
                print("ファイルメタデータの取得に失敗しました")
                return False

            mime_type = metadata.get("mimeType", "")

            # Google Docs形式の場合はエクスポート
            if "application/vnd.google-apps" in mime_type:
                print(f"Google Docs形式のファイルはサポートされていません: {mime_type}")
                return False

            # ファイルをダウンロード
            request = self.service.files().get_media(fileId=file_id)
            file_handle = io.BytesIO()
            downloader = MediaIoBaseDownload(file_handle, request)

            done = False
            while not done:
                status, done = downloader.next_chunk()
                if status:
                    print(f"   ダウンロード進捗: {int(status.progress() * 100)}%")

            # ファイルに書き込み
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(file_handle.getvalue())

            print(f"   ✅ ファイルをダウンロードしました: {output_path}")
            return True

        except Exception as e:
            print(f"   ❌ ファイルダウンロードエラー: {e}")
            return False

    def is_pdf(self, file_id: str) -> bool:
        """
        ファイルがPDF形式かチェック

        Args:
            file_id: チェックするファイルID

        Returns:
            PDF形式ならTrue、そうでなければFalse
        """
        metadata = self.get_file_metadata(file_id)
        if not metadata:
            return False

        mime_type = metadata.get("mimeType", "")
        return mime_type == "application/pdf"
