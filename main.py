import sys
import os
import traceback
import json 
import re
import logging
from flask import Flask, request, abort, Response
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage

# 導入核心模組和功能
import core.utils
from features.accounting import accounting_logic
# 假設您還會創建 features/weather.py 和 features/stock.py
# 雖然我們沒有這些檔案的程式碼，但先在這裡定義導入，遵循您的邏輯
# from features.weather import weather_check
# from features.stock import stock_check


# 設定日誌
logging.basicConfig(level=logging.INFO)

# --- 路徑設定 ---
# 確保 Python 能夠找到 core/ 和 features/ 目錄下的模組 (這是 Gunicorn 環境的標準做法)
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

# --- 全局配置和 LINE 初始化 (只執行一次) ---
try:
    # 在服務啟動時只載入一次配置，效率更高
    GLOBAL_CONFIG = core.utils.load_config() 
    LINE_CHANNEL_ACCESS_TOKEN = GLOBAL_CONFIG['LINE_CHANNEL_ACCESS_TOKEN']
    LINE_CHANNEL_SECRET = GLOBAL_CONFIG['LINE_CHANNEL_SECRET']
    
    # 初始化 LINE 物件
    line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
    handler = WebhookHandler(LINE_CHANNEL_SECRET)

    logging.info("LINE Bot configurations loaded successfully.")
    logging.info(f"使用的試算表金鑰: {GLOBAL_CONFIG.get('SPREADSHEET_KEY', 'N/A')}")
    logging.info(f"目標時區: {GLOBAL_CONFIG.get('TIMEZONE', 'N/A')}\n")

except Exception as e:
    logging.error(f"--- 致命錯誤: 初始化失敗 ---")
    logging.error(f"無法載入配置或初始化 Line Bot API: {e}")
    logging.error(traceback.format_exc())
    # 這裡不能 raise，否則 Flask 啟動會失敗，但功能會無法運作
    line_bot_api = None 
    handler = None


app = Flask(__name__)

# --- 訊息事件處理器 (使用 Line Bot SDK 的裝飾器模式更簡潔) ---
@handler.add(MessageEvent, message=TextMessage)
def handle_text_message(event):
    core.utils._init_config_()
    """處理所有文字訊息，分發給各個功能模組"""
    
    if line_bot_api is None:
        # 如果初始化失敗，嘗試回覆錯誤 (雖然在 LINE 平台可能看不到)
        return
        
    received_text = event.message.text
    response = None

    try:
        # --- 導入功能模組並判斷指令 ---
        
        if re.search(r'天氣|weather', received_text) is not None:
            from features.weather import weather_check 
            received_text = received_text.replace('台', '臺')
            response = weather_check(received_text)
            
        elif re.search(r'股票|stock', received_text) is not None:
            from features.stock import stock_check
            user_input = re.sub(r'[股票stock]', '', received_text).strip()
            response = stock_check(user_input)
            
        else:
            # 預設為記帳功能
            response = accounting_logic(received_text)
            
        # --- 回覆處理 ---
        if response is None:
            # 記帳功能返回 None，代表非記帳訊息
            line_bot_api.reply_message(event.reply_token, TextSendMessage('非記帳訊息，已忽略。'))
        else:
            line_bot_api.reply_message(event.reply_token, TextSendMessage(response))
            
    except Exception as e:
        logging.error(f"**致命錯誤:** 處理訊息 '{received_text}' 失敗。")
        logging.error(f"錯誤類型: {type(e).__name__}")
        logging.error(traceback.format_exc())
        
        # 發生錯誤時，回覆使用者錯誤訊息
        line_bot_api.reply_message(event.reply_token, TextSendMessage('處理您的請求時發生錯誤。請稍後再試。'))

# --- Webhook 路由處理 ---
@app.route("/callback", methods=['POST'])
def callback():
    """接收所有 LINE Webhook 請求"""
    if handler is None:
        # 如果 Line Bot API 初始化失敗，直接返回錯誤
        logging.error("LINE API Handler/Client not initialized. Check config.json.")
        return Response('Initialization Error', status=500, mimetype='text/plain')
        
    signature = request.headers.get("X-Line-Signature")
    body = request.get_data(as_text=True)
    
    try:
        # 處理實際事件
        handler.handle(body, signature)
        
    except InvalidSignatureError:
        logging.warning("Webhook: Invalid signature. Check your channel access token/secret.")
        return Response('Invalid signature', status=400, mimetype='text/plain')

    except Exception as e:
        # 捕捉在 handler.handle 期間發生的所有錯誤 (包括在 handle_text_message 中未處理的)
        logging.error("--- FATAL ERROR during handler.handle ---")
        logging.error(traceback.format_exc())
        
        # 即使發生錯誤，仍然返回 200 OK 給 LINE 平台，避免重試攻擊
        return Response('Internal Error Processed', status=200, mimetype='text/plain') 
        
    # 正常訊息處理成功後
    return Response('OK', status=200, mimetype='text/plain')

# Health Check 路由
@app.route("/", methods=['GET'])
def health_check():
    return 'Server is running', 200


if __name__ == "__main__":
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=True)

