import gspread
import datetime
import logging
import os
from oauth2client.service_account import ServiceAccountCredentials as sac
import pytz
import json

# 設定日誌
logging.basicConfig(level=logging.INFO)

# --- 全域配置緩存變數 ---
_CONFIG = None

# 1. 取得當前檔案 (core/utils.py) 的絕對路徑
CURRENT_FILE_DIR = os.path.dirname(os.path.abspath(__file__))
# 2. 構造 config.json 的絕對路徑 (從當前目錄向上移動一層)
CONFIG_PATH = os.path.join(CURRENT_FILE_DIR, '..', 'config.json')
# ------------------------------------------------------------------------

def load_config():
    """
    從 config.json 檔案中載入常數配置。
    使用緩存(_CONFIG)避免重複讀取，並加入錯誤處理。
    這個函式保證了：
    1. 讀取動作只在函式被呼叫時才執行 (避免導入時的錯誤)。
    2. 使用絕對路徑 (保證在任何目錄執行 main.py 都能找到 config.json)。
    """
    global _CONFIG
    if _CONFIG is not None:
        return _CONFIG
        
    try:
        # 使用構造好的絕對路徑 CONFIG_PATH 來開啟檔案
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            _CONFIG = json.load(f)
            
        logging.info(f"Configuration loaded from {CONFIG_PATH}.")
        return _CONFIG
        
    except FileNotFoundError:
        logging.error(f"致命錯誤: 配置檔案 {CONFIG_PATH} 不存在。請確認 config.json 位於根目錄！")
        raise FileNotFoundError(f"Configuration file {CONFIG_PATH} not found.")
        
    except json.JSONDecodeError as e:
        logging.error(f"致命錯誤: 配置檔案 {CONFIG_PATH} 的 JSON 格式錯誤。請檢查逗號或引號。Error: {e}")
        raise json.JSONDecodeError(f"Invalid JSON in {CONFIG_PATH}", e.doc, e.pos)
        


TIMEZONE = 'Asia/taipei'
SPREADSHEET_KEY = 'SPREADSHEET_KEY_PLACEHOLDER'
AUTH_JSON_FILE = 'token.json'
GS_SCOPES = ['https://spreadsheets.google.com/feeds']

def get_gspread_client():
    
    config = load_config() 
    logging.info(f"Loaded config in get_gspread_client: {config}")
    AUTH_JSON_FILE = config['AUTH_JSON_FILE'] 
    GS_SCOPES = config['GS_SCOPES']
    """建立 gspread 客戶端連線"""
    if not os.path.exists(AUTH_JSON_FILE):
        logging.error(f"FATAL ERROR: 服務帳戶金鑰 {AUTH_JSON_FILE} 不存在於容器中！")
        raise FileNotFoundError(f"{AUTH_JSON_FILE} not found in container.")

    cr = sac.from_json_keyfile_name(AUTH_JSON_FILE, GS_SCOPES)
    logging.info("Service account credentials created successfully.")
    gc = gspread.authorize(cr)
    logging.info("Gspread client authorized successfully.")
    return gc


def get_current_worksheet(gc):
    """取得或建立當月的工作表 (Worksheet)"""
    current_time = datetime.datetime.now(pytz.timezone(TIMEZONE))
    logging.info(f"Current time in {TIMEZONE}: {current_time}")
    sheet_title = current_time.strftime('%Y-%m')
    logging.info(f"Target sheet title: {sheet_title}")
    
    sheet = gc.open_by_key(SPREADSHEET_KEY)
    logging.info("Spreadsheet opened successfully.")
    try:
        wks = sheet.worksheet(sheet_title)
    except gspread.WorksheetNotFound:
        logging.info(f"Worksheet {sheet_title} not found. Creating a new one.")
        wks = sheet.add_worksheet(title=sheet_title, rows="1000", cols="4")
        
        # 寫入表頭
        listtitle=['Time', 'Item', 'Expense', 'Income']
        wks.append_row(listtitle)
    
    return wks, current_time


def write_row_to_sheet(row_data):
    """寫入單行資料到當月工作表"""
    try:
        gc = get_gspread_client()
        wks, _ = get_current_worksheet(gc)
        wks.append_row(row_data)
        return True
    except Exception as e:
        logging.error(f"Failed to write to sheet: {e}")
        return False
        
        
def get_all_records():
    """讀取當月工作表的所有記錄並返回 pandas DataFrame"""
    # 這裡需要確保您的 requirements.txt 有包含 pandas
    import pandas as pd 
    
    try:
        gc = get_gspread_client()
        logging.info("Gspread client created successfully.")
        wks, current_time = get_current_worksheet(gc)
        logging.info("Current worksheet obtained successfully.")
        data = wks.get_all_values()
        logging.info(f"Data retrieved: {data}")
        # 將第一行為欄位名稱
        df = pd.DataFrame(data[1:], columns=data[0])
        return df, current_time
        
    except Exception as e:
        logging.error(f"Failed to read from sheet: {e}")
        return None, None

def get_version():
    """取得應用程式版本資訊"""
    return "LineBotGitHub Version 1.1.1"

def _init_config_():
    """
    測試專用：初始化全域配置變數，避免在測試中重複讀取檔案。
    """
    global _CONFIG
    if _CONFIG is None:
        _CONFIG = load_config()
    global TIMEZONE
    TIMEZONE = _CONFIG['TIMEZONE']
    global SPREADSHEET_KEY
    SPREADSHEET_KEY = _CONFIG['SPREADSHEET_KEY']
    global GS_SCOPES
    GS_SCOPES = _CONFIG['GS_SCOPES']