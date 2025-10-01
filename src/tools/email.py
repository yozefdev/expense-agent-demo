"""
メール送信ツール

メール内容を標準出力に表示します（実際の送信は未実装）
"""


def send_email(to: str, subject: str, body: str, cc: str = None) -> str:
    """
    メールを送信

    Args:
        to: 宛先メールアドレス
        subject: 件名
        body: 本文
        cc: CCメールアドレス（オプション）

    Returns:
        送信結果
    """
    try:
        # メール内容を標準出力で表示
        print("\n" + "=" * 60)
        print("【メール送信】")
        print("=" * 60)
        print(f"To: {to}")
        if cc:
            print(f"CC: {cc}")
        print(f"Subject: {subject}")
        print(f"\n{body}")
        print("=" * 60 + "\n")

        # ここでメールを送信する
        # (実際のメール送信処理は実装されていません)

        return f"メールを送信しました（宛先: {to}）"

    except Exception as e:
        error_message = f"メール送信エラー: {str(e)}"
        print(f"\n❌ {error_message}\n")
        return error_message
