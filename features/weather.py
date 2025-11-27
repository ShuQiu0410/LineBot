import requests
from core.utils import load_config
def weather_check(address):
    
    config = load_config()
    code = config['WEATHER_API_KEY']
    url = [f'https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0001-001?Authorization={code}',
        f'https://opendata.cwa.gov.tw/api/v1/rest/datastore/O-A0003-001?Authorization={code}']
    result = {}
    for item in url:
        req = requests.get(item)   # 爬取目前天氣網址的資料
        data = req.json()
        station = data['records']['Station']
        for i in station:
            city = i['GeoInfo']['CountyName']
            area = i['GeoInfo']['TownName']
            if not f'{city}{area}' in result:
                result[city+area] = {
                    'weather' : i['WeatherElement']['Weather'],
                    'temp' : i['WeatherElement']['AirTemperature'],
                    'humid' : i['WeatherElement']['RelativeHumidity']
                }
    output = '找不到氣象資訊'
    for i in result:
        if i in address: # 如果地址裡存在 key 的名稱
            weather = result[i]['weather'] if result[i]['weather'] != False else ''
            temp = result[i]['temp'] if result[i]['temp'] != False else ''
            humid = result[i]['humid'] if result[i]['humid'] != False else ''
            
            weather = '☁️陰' if weather == '陰' else weather
            weather = '☀️晴' if weather == '晴' else weather
            weather = '🌧️雨' if weather == '雨' else weather
            weather = '🌦️陰有雨' if weather == '陰有雨' else weather
            
            output = f'「{i}」的天氣狀況「{weather}」，溫度 {temp} 度，相對濕度 {humid}%'
            break
    return output
