import core.utils
import re
import logging
# 注意：pandas 相關操作已移到 core/utils.py

logging.basicConfig(level=logging.INFO)

def _parse_input_to_record(text):
    """
    解析輸入文字，如果找到金額，則返回 (amount, description, type) 的 tuple。
    如果找不到金額或找到特殊指令，則返回 None。
    """
    
    # 檢查特殊指令：查帳
    if re.search(r'總|total|查帳', text) is not None:
        return 'QUERY_TOTAL', None, None
    
    if re.search(r'version|版本', text) is not None:
        return 'QUERY_VERSION', None, None
    
    # 匹配數字 (接受整數和小數)
    match = re.search(r'(\d+)', text)
    if not match:
        return None, None, None # 無法解析為記帳
        
    amount_str = match.group(1)
    
    try:
        amount = float(amount_str)
    except ValueError:
        return None, None, None
        
    # 處理描述
    description = text.replace(amount_str, '').strip()
    description = re.sub(r'[元塊$]', '', description).strip()
    
    if not description:
        description = "未分類支出"
        
    income_pattern = re.compile(r'賺|收入|進帳|收款|薪水|收到|發薪')
    tpe = "income" if income_pattern.search(description) else "expense"
    
    return amount, description, tpe


def _calculate_total():
    """計算並返回總支出和總收入的訊息字串"""
    df, _ = core.utils.get_all_records()
    
    if df is None or df.empty:
        return "⚠️ 目前工作表沒有找到任何記錄，無法查帳。"
        
    try:
        # 轉換為數字，錯誤值用 0 填充
        total_expense = df["Expense"].replace('', 0).astype(float).sum()
        total_income = df["Income"].replace('', 0).astype(float).sum()
        
        return (
            f"📊 查帳結果：\n"
            f"總支出: {total_expense:,.0f} 元\n"
            f"總收入: {total_income:,.0f} 元\n"
            f"餘額: {total_income - total_expense:,.0f} 元"
        )
    except Exception as e:
        logging.error(f"Error calculating total: {e}")
        return "❌ 計算總結時發生錯誤。請檢查工作表數據格式。"


def accounting_logic(text):
    """
    主記帳邏輯入口：解析輸入、執行操作並返回回覆訊息。
    返回: str
    """
    result = _parse_input_to_record(text)
    action, description, tpe = result
    
    if action == 'QUERY_TOTAL':
        return _calculate_total()
        
    if action == 'QUERY_VERSION':
        return core.utils.get_version()
    
    if action is None:
        return None # 不是記帳或指令，讓其他 handler 處理
        
    amount = action # 實際上 action 就是 amount
    
    # 取得當前時間並寫入資料
    current_time_str = core.utils.get_all_records()[1].strftime('%Y-%m-%d') # 使用 get_all_records 取得時間
    
    if tpe == "expense":
        row = [current_time_str, description, amount, 0]
    elif tpe == "income":
        row = [current_time_str, description, 0, amount]
    else:
        return "❌ 內部錯誤：記帳類型無法確定。"
        
    if core.utils.write_row_to_sheet(row):
        return f"✅ 已記錄 {tpe}：{description}，金額：{amount:,.0f} 元"
    else:
        return "❌ 寫入 Google Sheets 失敗。請檢查權限和連線。"