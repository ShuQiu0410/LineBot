import sys
import os
import traceback
# 導入記帳功能邏輯
from features.accounting import accounting_logic
import core.utils
import re
import logging

# 確保 Python 能夠找到 core/ 和 features/ 目錄下的模組
current_dir = os.path.dirname(os.path.abspath(__file__))
# 移除可能存在的 main.py 路徑，確保環境乾淨
if current_dir in sys.path:
    sys.path.remove(current_dir)
# 確保 core 和 features 的父目錄在路徑中
parent_dir = os.path.abspath(os.path.join(current_dir, '..'))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)



from flask import Flask, request, abort
import json   
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import TextSendMessage
from features.accounting import write_sheet

app = Flask(__name__)

@app.route("/callback", methods=['POST'])
def callback():
    from core.utils import load_config
    config = load_config()
    LINE_CHANNEL_ACCESS_TOKEN = config['LINE_CHANNEL_ACCESS_TOKEN']
    LINE_CHANNEL_SECRET = config['LINE_CHANNEL_SECRET']
    line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
    body = request.get_data(as_text=True)
    signature = request.headers['X-Line-Signature']
    handler = WebhookHandler(LINE_CHANNEL_SECRET)
    try:

        # 綁定訊息回傳的相關資訊
        handler.handle(body, signature)

        # 解析 LINE 訊息
        json_data = json.loads(body)
        event = json_data['events'][0]
        tk = event['replyToken']
        msg_type = event['message']['type']

        # 只處理文字訊息
        if msg_type != 'text':
            line_bot_api.reply_message(tk, TextSendMessage('你傳的不是文字呦～'))
            return 'OK'
        try:
            import core.utils
            config = core.utils.load_config()
            logging.info(f"使用的試算表金鑰: {config['SPREADSHEET_KEY']}")
            logging.info(f"目標時區: {config['TIMEZONE']}\n")
        except Exception as e:
            logging.warning(f"警告: 無法導入 core.utils。請確認 core/utils.py 檔案正確。錯誤: {e}")
            
        user_input = event['message']['text']
        try:
            # 呼叫核心邏輯
            if re.search(r'天氣|weather', user_input) is not None:
                from features.weather import weather_check
                user_input = user_input.replace('台', '臺')
                response = weather_check(user_input)
            elif re.search(r'股票|stock', user_input) is not None:
                from features.stock import stock_check
                user_input = re.sub(r'[股票stock]', '', user_input).strip()
                response = stock_check(user_input)
            else:
                response = accounting_logic(user_input)
            
            if response is None:
                line_bot_api.reply_message(tk, TextSendMessage('非設定指令或記帳訊息，已忽略。'))
            else:
                line_bot_api.reply_message(tk, TextSendMessage(response))
                
        except Exception as e:
            logging.error(f"**致命錯誤:** 測試 '{user_input}' 失敗。")
            logging.error(f"錯誤類型: {type(e).__name__}")
            logging.error(traceback.format_exc())
            logging.error("-" * 30)
            line_bot_api.reply_message(tk, TextSendMessage('處理您的請求時發生錯誤。請稍後再試。'))

    except InvalidSignatureError:

        print("Invalid signature. Check your channel access token/secret.")

        return 'Invalid signature', 400

    except Exception as e:

        # <<< --- 請專注這裡的修正 --- >>>

        # 打印出完整的錯誤類型和訊息，這會在 Cloud Run 日誌中顯示

        import traceback

        print("--- FATAL APPLICATION ERROR ---")

        print(traceback.format_exc())

        print(f"Error processing LINE webhook: {e}")

        # <<< --- 修正結束 --- >>>

        # 捕捉 Gspread 或其他錯誤

        print(f"Error processing LINE webhook: {e}")

        return 'Internal Server Error', 500

       

    return 'OK'
