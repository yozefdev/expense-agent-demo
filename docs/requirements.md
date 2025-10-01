# 経費精算エージェント 要件定義書

**バージョン**: 3.0
**作成日**: 2025年10月1日
**対象**: 経費精算自動化システム（デモ版）

---

## 目次

1. [システム概要](#1-システム概要)
2. [システム構成](#2-システム構成)
3. [処理フロー](#3-処理フロー)
4. [機能要件](#4-機能要件)
5. [LangGraphエージェント設計](#5-langgraphエージェント設計)
6. [データ設計](#6-データ設計)
7. [環境設定](#7-環境設定)
8. [ファイル構成](#8-ファイル構成)

---

## 1. システム概要

Google DriveにアップロードされたレシートPDFを自動的に読み取り、経費ルールに基づいて検証し、Google Sheetsに登録するAIエージェントのデモシステム。

### 1.1 目的

- LangGraphを使用したAIエージェントのデモンストレーション
- Gemini APIによる画像ベースPDF処理の実装例
- Google API連携の実装パターンの提示

### 1.2 トリガー方式

**本番想定**: Google Driveへのファイルアップロード時にプッシュ通知でファイルIDを受け取る

**デモ実装**: コマンドライン引数でファイルIDを直接指定

```bash
uv run python main.py <google_drive_file_id>
```

---

## 2. システム構成

### 2.1 技術スタック

| カテゴリ | 技術 |
|---------|------|
| **言語** | Python 3.13 |
| **AIフレームワーク** | LangChain, LangGraph |
| **LLM** | Gemini 2.0 Flash |
| **PDF処理** | Gemini Vision API（画像ベース読み取り） |
| **処理トリガー** | ファイルIDを受け取るPythonスクリプト |
| **デプロイ** | ローカル実行 |

### 2.2 使用API

- **Google Drive API**: ファイルダウンロード、オーナー情報取得
- **Google Sheets API**: 経費データ登録
- **Gemini API**: PDF解析、経費判定処理

### 2.3 システムアーキテクチャ

```
┌─────────────────┐
│  ファイルID入力  │ コマンドライン引数
└────────┬────────┘
         │
         ↓
┌─────────────────────────────┐
│      main.py               │ エントリーポイント
└────────┬────────────────────┘
         │
         ↓
┌──────────────────────────┐
│ Step 1: ファイル形式検証  │ PDF形式チェック
└────────┬─────────────────┘
         │
         ↓
┌─────────────────────┐
│ Step 2: オーナー取得 │ Drive API
└────────┬────────────┘
         │
         ↓
┌─────────────────────┐
│ Step 3: ファイルDL   │ 一時ディレクトリ
└────────┬────────────┘
         │
         ↓
┌──────────────────────────────────┐
│  Step 4: LangGraph エージェント   │
│  ┌────────────────────────────┐  │
│  │ ノード1: レシート読み取り    │  │
│  │ ノード2: ルール取得         │  │
│  │ ノード3: 経費検証           │  │
│  │ ノード4: Sheets登録         │  │
│  │ ノード5: メール通知         │  │
│  └────────────────────────────┘  │
└────────┬─────────────────────────┘
         │
         ↓
┌─────────────────────┐
│ Step 5: クリーンアップ│ 一時ファイル削除
└─────────────────────┘
```

---

## 3. 処理フロー

### 3.1 メインフロー

1. **ファイル形式検証**: PDF形式チェック
2. **オーナー情報取得**: Drive APIでファイルオーナーを特定
3. **ファイルダウンロード**: 一時ディレクトリ(`temp/`)にPDFをダウンロード
4. **LangGraphエージェント実行**: 5つのノードで処理
5. **クリーンアップ**: 一時ファイル削除

### 3.2 LangGraphワークフロー

```
レシート読み取り → 経費ルール取得 → 経費検証 → 経費登録 → メール通知
```

各ノードは直線的に実行され、状態を次のノードに引き継ぐ。

---

## 4. 機能要件

### 4.1 ファイル形式検証機能

| ID | 要件 | 実装状況 |
|----|------|---------|
| FR-01 | PDF形式のファイルのみ受け付ける | ✅ 実装済み |
| FR-02 | ファイルメタデータの取得 | ✅ 実装済み |

### 4.2 ユーザー特定機能

| ID | 要件 | 実装状況 |
|----|------|---------|
| FR-03 | Drive APIでファイルオーナーを特定 | ✅ 実装済み |
| FR-04 | オーナーのメールアドレスを取得 | ✅ 実装済み |

### 4.3 レシート解析機能

| ID | 要件 | 実装状況 |
|----|------|---------|
| FR-05 | PDFから店舗名、日付、金額、品目、支払い方法を抽出 | ✅ 実装済み |
| FR-06 | Gemini Vision APIでPDFを画像として解析 | ✅ 実装済み |

### 4.4 妥当性判断機能

| ID | 要件 | 実装状況 |
|----|------|---------|
| FR-07 | 業務関連性の判断（カテゴリ分類） | ✅ 実装済み |
| FR-08 | 金額の妥当性チェック（上限金額チェック） | ✅ 実装済み |
| FR-09 | 日付の妥当性チェック（申請期限内か） | ✅ 実装済み |
| FR-10 | 判断根拠を記録 | ✅ 実装済み |

### 4.5 経費登録機能

| ID | 要件 | 実装状況 |
|----|------|---------|
| FR-11 | Google Sheetsに経費データを登録 | ✅ 実装済み |
| FR-12 | pandas DataFrameを使用した行追加 | ✅ 実装済み |
| FR-13 | ステータス（approved/pending）の記録 | ✅ 実装済み |

### 4.6 通知機能

| ID | 要件 | 実装状況 |
|----|------|---------|
| FR-14 | メール件名・本文の生成 | ✅ 実装済み |
| FR-15 | メール送信処理 | ⏸️ コメントのみ |

---

## 5. LangGraphエージェント設計

### 5.1 エージェントアーキテクチャ

**使用フレームワーク**: LangGraph

**選定理由**:
- 明確な状態管理
- ノード間の依存関係を視覚的に定義可能
- デバッグが容易

### 5.2 状態定義

```python
class ExpenseState(TypedDict):
    file_id: str              # ファイルID
    file_path: str            # ローカルファイルパス
    uploader_email: str       # アップロード者メール
    uploader_name: str        # アップロード者名
    receipt_data: dict        # レシート情報
    rules: str                # 経費ルール
    validation_result: dict   # 検証結果
    registration_result: str  # 登録結果
    notification_result: str  # 通知結果
    error: str                # エラー情報
```

### 5.3 ノード定義

#### ノード1: `read_receipt`

**目的**: PDFからレシート情報を抽出（Gemini Vision API使用）

**処理方法**:
1. PDFファイルを画像として読み込み（pdf2image）
2. Base64エンコード
3. Gemini Vision APIに送信
4. 構造化データ（JSON）として返却

**出力**:
- `store_name`: 店舗名
- `date`: 日付（YYYY-MM-DD形式）
- `amount`: 金額（円）
- `items`: 品目リスト
- `payment_method`: 支払い方法

#### ノード2: `get_rules`

**目的**: 経費精算ルールを取得

**処理方法**:
- `docs/経費精算ルール.txt`からルールを読み込み
- テキストとして返す

**出力**: 経費ルールのテキスト

#### ノード3: `validate`

**目的**: Gemini APIによる経費妥当性判定

**処理方法**:
1. レシート情報と経費ルールをプロンプトに組み込む
2. Gemini 2.0 Flash（temperature=0）で判定
3. JSON形式で結果を取得

**出力**:
- `category`: 経費区分（交通費、会議費、備品費、接待費）
- `status`: approved（承認）/ pending（保留）
- `reason`: 判定理由

#### ノード4: `register`

**目的**: Google Sheetsに経費を登録

**処理方法**:
1. 既存データをDataFrameとして読み込み
2. 新しい行を追加
3. DataFrame全体を書き戻し

**登録項目**:
- 申請日時、申請者メール、申請者氏名
- 経費日付、店舗名、金額、経費区分
- ステータス、判定理由、レシートURL、処理日時

#### ノード5: `notify`

**目的**: メール通知

**処理方法**:
- 件名と本文を生成
- 標準出力に表示（実際の送信処理はコメントのみ）

**通知内容**:
- 申請情報（申請者、店舗、金額、日付）
- 判定結果（カテゴリ、ステータス、理由）
- レシートURL

### 5.4 モデル設定

**使用モデル**: Gemini 2.0 Flash

**設定**:
- `temperature`: 0（一貫した判定のため）
- `max_output_tokens`: 2048
- `timeout`: 30秒

---

## 6. データ設計

### 6.1 スプレッドシート構成

**シート名**: `申請一覧`

| 列名 | データ型 | 説明 |
|------|---------|------|
| 申請日時 | DATETIME | アップロード日時 |
| 申請者メール | TEXT | メールアドレス |
| 申請者氏名 | TEXT | 氏名 |
| 経費日付 | DATE | レシート日付 |
| 店舗名 | TEXT | 店舗名 |
| 金額 | NUMBER | 円 |
| 経費区分 | TEXT | 交通費/会議費/備品費/接待費 |
| ステータス | TEXT | approved/pending |
| 判定理由 | TEXT | AIの判断根拠 |
| レシートURL | TEXT | Drive URL |
| 処理日時 | DATETIME | 処理完了日時 |

### 6.2 経費区分の定義

| 区分 | 上限金額 | 申請期限 |
|------|---------|---------|
| 交通費 | ¥50,000 | 30日以内 |
| 会議費 | ¥30,000 | 30日以内 |
| 備品費 | ¥100,000 | 30日以内 |
| 接待費 | ¥50,000 | 30日以内 |

### 6.3 経費ルール

**ファイル**: `docs/経費精算ルール.txt`

**内容**:
- 各カテゴリの上限金額
- 申請期限（レシート日付から30日以内）
- 接待費は参加者名と目的の記載が必須

---

## 7. 環境設定

### 7.1 必要な認証情報

#### Google Cloud Project設定

1. **プロジェクト作成**: Google Cloud Consoleでプロジェクト作成

2. **APIの有効化**:
   - Google Drive API
   - Google Sheets API

3. **認証情報の作成**:
   - Service Accountを作成
   - JSONキーをダウンロード
   - `service_account.json`として保存
   - Google SheetsにService Accountのメールアドレスを編集者として共有

### 7.2 環境変数

**`.env`ファイル**:

```bash
# Gemini API
GEMINI_API_KEY=your_api_key_here

# Google Sheets
EXPENSE_SHEET_ID=your_spreadsheet_id_here

# 管理者メール
ADMIN_EMAIL=admin@example.com
```

### 7.3 必要なPythonライブラリ

```txt
# LangChain
langchain==0.3.17
langchain-google-genai==2.0.8
langgraph==0.2.60

# Google APIs
google-api-python-client==2.159.0
google-auth==2.37.0
google-generativeai==0.8.3

# PDF処理
pdf2image==1.17.0
Pillow==11.0.0

# データ処理
pandas==2.2.3
gspread==6.1.4
gspread-dataframe==4.0.0

# その他
python-dotenv==1.0.1
```

---

## 8. ファイル構成

### 8.1 プロジェクト構造

```
expense-agent-demo/
├── main.py                       # エントリーポイント
├── pyproject.toml                # プロジェクト設定（uv）
├── .env                          # 環境変数
├── service_account.json          # Google認証情報
│
├── src/
│   ├── agent/
│   │   └── expense_agent.py      # LangGraphエージェント
│   │
│   ├── tools/
│   │   ├── read_receipt.py       # PDF読み取りツール
│   │   ├── rules.py              # 経費ルール取得
│   │   ├── expense.py            # 経費登録ツール
│   │   └── email.py              # メール送信ツール
│   │
│   └── utils/
│       ├── drive_client.py       # Google Drive API
│       ├── sheets_client.py      # Google Sheets API
│       └── gmail_client.py       # Gmail API
│
├── tests/                        # ユニットテスト
│   ├── test_read_receipt.py
│   ├── test_rules.py
│   ├── test_expense.py
│   └── test_email.py
│
└── docs/                         # ドキュメント
    ├── requirements.md           # 本ドキュメント
    └── 経費精算ルール.txt         # 経費ルール
```

### 8.2 主要ファイルの役割

#### `main.py`

エントリーポイント。以下の処理を順次実行:
1. ファイルID受け取り
2. ファイル形式検証
3. オーナー情報取得
4. ファイルダウンロード
5. LangGraphエージェント実行
6. クリーンアップ

#### `src/agent/expense_agent.py`

LangGraphエージェントの実装:
- 5つのノードを定義
- StateGraphで状態管理
- 直線的なフローを構築

#### `src/tools/read_receipt.py`

PDF読み取りツール:
- pdf2imageでPDFを画像化
- Gemini Vision APIで情報抽出
- JSON形式で返却

#### `src/tools/expense.py`

経費登録ツール:
- pandas DataFrameでデータ操作
- gspread-dataframeでSheets更新
- ヘッダー行に合わせてデータ整形

#### `src/utils/drive_client.py`

Drive API操作:
- ファイルメタデータ取得
- ファイルダウンロード
- オーナー情報取得
