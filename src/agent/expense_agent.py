"""
経費精算エージェント

LangGraphを使用して経費精算を自動化します。
"""

import os
from typing import TypedDict, Annotated, Literal
from datetime import datetime
from pathlib import Path

from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import settings
from src.tools.read_receipt import read_receipt_pdf
from src.tools.rules import get_expense_rules
from src.tools.expense import register_expense
from src.tools.email import send_email


# 状態の定義
class ExpenseState(TypedDict):
    """経費精算処理の状態"""

    file_id: str
    file_path: str
    uploader_email: str
    uploader_name: str
    receipt_data: dict
    rules: str
    validation_result: dict
    registration_result: str
    notification_result: str
    error: str


class ExpenseAgent:
    """LangGraphベースの経費精算エージェント"""

    def __init__(self):
        """初期化"""
        # 環境変数を設定（LangChain Google GenAI用）
        os.environ["GOOGLE_API_KEY"] = settings.GOOGLE_API_KEY

        # Gemini モデルの初期化
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash-exp",
            temperature=0,  # 一貫した判定のため
            max_output_tokens=2048,
        )

        # ワークフローの構築
        self.workflow = self._build_workflow()
        self.app = self.workflow.compile()

    def _build_workflow(self) -> StateGraph:
        """LangGraphワークフローを構築"""
        workflow = StateGraph(ExpenseState)

        # ノードを追加
        workflow.add_node("read_receipt", self._read_receipt_node)
        workflow.add_node("get_rules", self._get_rules_node)
        workflow.add_node("validate", self._validate_node)
        workflow.add_node("register", self._register_node)
        workflow.add_node("notify", self._notify_node)

        # エッジを設定
        workflow.set_entry_point("read_receipt")
        workflow.add_edge("read_receipt", "get_rules")
        workflow.add_edge("get_rules", "validate")
        workflow.add_edge("validate", "register")
        workflow.add_edge("register", "notify")
        workflow.add_edge("notify", END)

        return workflow

    def _read_receipt_node(self, state: ExpenseState) -> ExpenseState:
        """レシート読み取りノード"""
        print("\n📄 ノード: レシート読み取り")

        receipt_data = read_receipt_pdf(state["file_path"])

        if "error" in receipt_data:
            state["error"] = receipt_data["error"]
            return state

        state["receipt_data"] = receipt_data
        print(
            f"   ✅ レシート情報を抽出しました: {receipt_data.get('store_name', 'N/A')}"
        )
        return state

    def _get_rules_node(self, state: ExpenseState) -> ExpenseState:
        """経費ルール取得ノード"""
        print("\n📋 ノード: 経費ルール取得")

        rules = get_expense_rules()
        state["rules"] = rules
        print("   ✅ 経費ルールを取得しました")
        return state

    def _validate_node(self, state: ExpenseState) -> ExpenseState:
        """経費検証ノード（Gemini LLMで判定）"""
        print("\n🔍 ノード: 経費検証")

        receipt_data = state["receipt_data"]
        rules = state["rules"]

        # Geminiに判定を依頼
        prompt = f"""
        あなたは経費精算システムの判定AIです。以下のレシート情報と経費ルールに基づいて判定してください。

        【レシート情報】
        - 店舗名: {receipt_data.get('store_name', 'N/A')}
        - 日付: {receipt_data.get('date', 'N/A')}
        - 金額: {receipt_data.get('amount', 'N/A')}円
        - 品目: {receipt_data.get('items', [])}
        - 支払い方法: {receipt_data.get('payment_method', 'N/A')}

        【経費ルール】
        {rules}

        【判定基準】
        1. カテゴリの妥当性を判定
        2. 金額が上限内か確認
        3. 申請期限（30日以内）を確認
        4. 承認（approved）または保留（pending）を決定

        【出力形式】
        以下のJSON形式で出力してください:
        {{
            "category": "カテゴリ名",
            "status": "approved または pending",
            "reason": "判定理由（日本語で簡潔に）"
        }}
        """

        try:
            response = self.llm.invoke(prompt)
            import json

            # レスポンスからJSONを抽出
            response_text = response.content.strip()

            # JSONブロックがある場合は抽出
            if "```json" in response_text:
                json_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_text = response_text.split("```")[1].split("```")[0].strip()
            else:
                json_text = response_text

            validation_result = json.loads(json_text)
            state["validation_result"] = validation_result

            print(
                f"   ✅ 判定完了: {validation_result.get('status', 'N/A')} - {validation_result.get('reason', 'N/A')}"
            )

        except Exception as e:
            print(f"   ❌ 判定エラー: {e}")
            state["validation_result"] = {
                "category": "不明",
                "status": "pending",
                "reason": f"判定エラー: {str(e)}",
            }

        return state

    def _register_node(self, state: ExpenseState) -> ExpenseState:
        """経費登録ノード"""
        print("\n💾 ノード: 経費登録")

        receipt_data = state["receipt_data"]
        validation = state["validation_result"]

        # 経費登録
        result = register_expense(
            user_email=state["uploader_email"],
            user_name=state["uploader_name"],
            date=receipt_data.get("date", datetime.now().strftime("%Y-%m-%d")),
            store=receipt_data.get("store_name", "不明"),
            amount=receipt_data.get("amount", 0),
            category=validation.get("category", "不明"),
            status=validation.get("status", "pending"),
            reason=validation.get("reason", ""),
            receipt_url=f"https://drive.google.com/file/d/{state['file_id']}/view",
        )

        state["registration_result"] = result
        print(f"   ✅ {result}")
        return state

    def _notify_node(self, state: ExpenseState) -> ExpenseState:
        """通知ノード"""
        print("\n📧 ノード: メール通知")

        validation = state["validation_result"]
        receipt_data = state["receipt_data"]
        status = validation.get("status", "pending")

        # ユーザー向けメール本文作成
        subject = f"経費精算結果: {status.upper()}"
        body = f"""経費精算の処理が完了しました。

【申請情報】
- 申請者: {state['uploader_name']} ({state['uploader_email']})
- 店舗名: {receipt_data.get('store_name', 'N/A')}
- 金額: {receipt_data.get('amount', 0):,}円
- 日付: {receipt_data.get('date', 'N/A')}

【判定結果】
- カテゴリ: {validation.get('category', 'N/A')}
- ステータス: {status}
- 理由: {validation.get('reason', 'N/A')}

【レシートURL】
https://drive.google.com/file/d/{state['file_id']}/view

--
経費精算エージェント"""

        # ユーザーへメール送信（常に送信）
        result = send_email(to=state["uploader_email"], subject=subject, body=body)
        print(f"   ✅ ユーザーへ通知: {result}")

        # pendingの場合は管理者にも送信
        if status == "pending":
            admin_subject = f"【承認依頼】経費精算: {state['uploader_name']}"
            admin_body = f"""経費精算の承認依頼です。

【申請情報】
- 申請者: {state['uploader_name']} ({state['uploader_email']})
- 店舗名: {receipt_data.get('store_name', 'N/A')}
- 金額: {receipt_data.get('amount', 0):,}円
- 日付: {receipt_data.get('date', 'N/A')}

【判定結果】
- カテゴリ: {validation.get('category', 'N/A')}
- ステータス: 承認待ち (pending)
- 理由: {validation.get('reason', 'N/A')}

【レシートURL】
https://drive.google.com/file/d/{state['file_id']}/view

--
経費精算エージェント"""
            admin_result = send_email(
                to=settings.ADMIN_EMAIL, subject=admin_subject, body=admin_body
            )
            print(f"   ✅ 管理者へ通知: {admin_result}")
            state["notification_result"] = f"{result} / {admin_result}"
        else:
            state["notification_result"] = result

        return state

    def process(
        self, file_id: str, file_path: str, uploader_email: str, uploader_name: str
    ) -> dict:
        """
        経費精算を処理

        Args:
            file_id: Google DriveのファイルID
            file_path: PDFファイルのローカルパス
            uploader_email: アップロード者のメールアドレス
            uploader_name: アップロード者の名前

        Returns:
            処理結果
        """
        # 初期状態
        initial_state: ExpenseState = {
            "file_id": file_id,
            "file_path": file_path,
            "uploader_email": uploader_email,
            "uploader_name": uploader_name,
            "receipt_data": {},
            "rules": "",
            "validation_result": {},
            "registration_result": "",
            "notification_result": "",
            "error": "",
        }

        # ワークフロー実行
        result = self.app.invoke(initial_state)

        return result
