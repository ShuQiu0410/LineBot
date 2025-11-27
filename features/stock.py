import requests
import json
import pandas as pd
import re
import logging
from io import StringIO # 解決 pandas.read_html 的 FutureWarning

# 設置日誌
logging.basicConfig(level=logging.INFO)

# --- 全域變數：僅在模組載入時初始化一次 ---
# 儲存股票代碼和名稱對應表，用於加速查詢
stock_code_dict = {}
stock_name_dict = {}

def stock_code():
    """
    從證券交易所網站獲取所有股票代碼和名稱，並填充到全域字典中。
    此函式只應在模組載入時執行一次。
    """
    global stock_code_dict
    global stock_name_dict
    
    logging.info("開始從 TWSE 獲取所有股票代碼清單...")
    
    try:
        # 獲取網頁內容
        res = requests.get("https://isin.twse.com.tw/isin/C_public.jsp?strMode=2", timeout=10)
        res.raise_for_status() # 對於非 200 狀態碼拋出異常
        
        # 使用 StringIO 包裹 res.text 解決 pandas 的 FutureWarning
        df = pd.read_html(StringIO(res.text))[0] 
        df.columns = ['有價證券代號及名稱', '國際證券辨識號碼(ISIN Code)', '上市日', '市場別', '產業別', 'CFICode', '備註']

        # 儲存股票代碼
        count = 0
        for code in df['有價證券代號及名稱']:
            # 使用全形空格 '　' 分割代碼和名稱
            stackCode = code.split('　')
            
            # 檢查是否為 4 位數字的股票代碼
            if len(stackCode) == 2 and re.match(r'^\d{4}$', stackCode[0]):
                stock_code_dict[stackCode[0]] = stackCode[1]
                stock_name_dict[stackCode[1]] = stackCode[0]
                count += 1
                
        logging.info(f"股票代碼清單獲取完成，共載入 {count} 筆資料。")
        
    except requests.exceptions.RequestException as e:
        logging.error(f"獲取股票代碼清單時發生網路錯誤: {e}")
    except Exception as e:
        logging.error(f"解析股票代碼清單時發生未知錯誤: {e}")

# --- 模組載入時立即執行一次股票代碼獲取 ---
# 這樣可以確保在第一次呼叫 stock_check 前，字典已經準備好
stock_code()
# ----------------------------------------


def stock_check(code_or_name):
    """
    檢查並獲取指定股票代碼或名稱的最新資訊。
    """
    # 確保參數是字串並去除前後空白
    code_or_name = str(code_or_name).strip()
    code = code_or_name
    
    # 1. 檢查並轉換名稱為代碼
    if not code.isdigit() or len(code) != 4:
        try:
            # 如果輸入不是 4 位數字，則視為名稱並嘗試查找代碼
            code = stock_name_dict[code]
            logging.info(f"名稱轉換成功: {code_or_name} -> {code}")
        except KeyError:
            return f"找不到股票名稱「{code_or_name}」對應的代碼。請確認名稱是否正確。"
        except Exception as e:
            # 處理全域字典可能為空或其他意外錯誤
            logging.error(f"股票名稱轉換時發生錯誤: {e}")
            return "股票查詢功能初始化錯誤，請稍後再試。"

    # 2. 確保代碼存在對應名稱 (理論上在轉換步驟已確認)
    if code not in stock_code_dict:
         return f"找不到代碼「{code}」的股票名稱，可能代碼清單未成功載入。"
         
    # 3. 獲取單一股票的歷史數據 (最新一筆為最新收盤價)
    try:
        stock_name = stock_code_dict[code]
        logging.info(f"開始獲取股票 {code} ({stock_name}) 的最新資訊...")
        
        # 由於 twse API 預設回傳的是歷史日資料的 JSON 格式，只需取最後一筆
        req = requests.get(
            f'https://www.twse.com.tw/exchangeReport/STOCK_DAY?response=json&date=&stockNo={code}',
            timeout=10 # 設定超時時間
        )
        req.raise_for_status()
        data = req.json()
        
        if data['stat'] != 'OK' or 'data' not in data or not data['data']:
            return f"股票代碼「{code}」: 找不到該股票代碼的資訊或資料未更新。"
            
        latest = data['data'][-1]
        
        # 數據欄位索引 (根據 TWSE API 結構)
        # latest[0]: 日期
        # latest[4]: 最高價
        # latest[5]: 最低價
        # latest[6]: 收盤價
        # latest[7]: 漲跌價差
        
        output = (
            f'股票代碼 {code} 名稱 {stock_name}\n'
            f'最新收盤價為 {latest[6]} 元 \n'
            f'最高價為 {latest[4]} 元 \n'
            f'最低價為 {latest[5]} 元 \n'
            f'漲跌價差為 {latest[7]} 元 \n'
            f'(日期: {latest[0]})'
        )
        logging.info(f"股票查詢成功: {code}")
        return output
        
    except requests.exceptions.RequestException as e:
        logging.error(f"獲取股票數據時發生網路錯誤: {e}")
        return f"股票查詢失敗: 網路連線錯誤或 TWSE API 無法存取。"
    except json.JSONDecodeError:
        logging.error(f"獲取股票數據時 JSON 解析錯誤。")
        return "股票查詢失敗: 伺服器回傳了無效的資料格式。"
    except Exception as e:
        logging.error(f"處理股票查詢時發生未知錯誤: {e}")
        return f"股票查詢發生未知錯誤，請檢查日誌。"

# 測試呼叫 (這行可能會在您最終的 Line Bot 環境中被移除或註釋掉，
# 因為 Line Bot 通常由 main.py 裡的事件處理器驅動)
# print(stock_check("2330"))