# LineBot
 
## 設定
請先到Google Cloud申請Google Sheet API與token.json並將其放置於根目錄中，並將`SPREADSHEET_KEY`放置於config.json中

到Line Developer中申請一個帳號，並將其`CHANNEL_ACCESS_TOKEN`與`CHANNEL_SECRET`複製到config.json中

[到氣象資料開放平台](https://opendata.cwa.gov.tw/index)中申請帳號並取得授權碼，複製到config.json中

just test git command and push to github

## 如何使用
透過傳送訊息給LINE的帳號，程式將自動處理訊息
### 天氣
請輸入關鍵字 **天氣** + **地名** 如`天氣台北市信義區` `高雄市岡山區的天氣` 等等
### 股票
請輸入關鍵字 **股票** + **代碼/名稱** 如`股票2330` `台積電 股票`
### 記帳
請輸入關鍵字 **數字** + **屬性詞** 如果偵測到諸如 `賺 收入 薪水`等關鍵字，即會解析為收入，其餘為支出
### 查帳
請輸入關鍵字 **查帳** 或 **總** 即可計算當月的收入與支出

## 未實現功能
- 目前只能輸入台灣證交所提供的股票名稱與代碼
- 目前只支援正體中文的輸入與輸出
