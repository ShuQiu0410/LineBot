import requests
import json


def load_json(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data


def stock_check(code):
    if not code.isdigit() or len(code) not in [4]:
        try:
            code = load_json(r"test copy/features/name_to_code.json")[code]
        except KeyError:
            return "找不到該股票名稱的代碼"
    req = requests.get(f'https://www.twse.com.tw/exchangeReport/STOCK_DAY?response=json&date=&stockNo={code}')
    data = req.json()
    if 'data' not in data:
        return "找不到該股票代碼的資訊"
    latest = data['data'][-1]
    date = latest[0]
    close_price = latest[6]
    high_price = latest[4]
    low_price = latest[5]
    price_difference = latest[7]
    output = f'股票代碼 {code} 名稱 {load_json(r"test copy/features/code_to_name.json")[code]}\n最新收盤價為 {close_price} 元 \n最高價為 {high_price} 元 \n最低價為 {low_price} 元 \n漲跌價差為 {price_difference} 元 \n(日期: {date})'
    return output
