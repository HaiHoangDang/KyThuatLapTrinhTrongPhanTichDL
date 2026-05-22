premier_league_analytics/
│
├── crawler/
│   ├── fbref/
│   │   ├── player_stats.py   # Sử dụng thư viện soccerData để lấy dữ liệu : ## pip install soccerdata selenium pandas
│   │   ├── advanced_stats.py  
│   │   └── utils.py     
│   │
│   ├── transfermarkt/
│   │   ├── market_value.py
│   │   ├── metadata.py
│   │   └── utils.py
│   │
│   ├── understat/
│   │   ├── xg_stats.py
│   │   └── utils.py
│   │
│   └── common/
│       ├── headers.py
│       ├── retry.py
│       └── request_helper.py
│
├── raw_data/
│   ├── fbref/
│   ├── transfermarkt/
│   └── understat/
│
├── processed_data/
│   ├── cleaned/
│   ├── mapped/
│   └── features/
│
├── etl/
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   ├── cleaner.py
│   ├── mapper.py
│   └── feature_engineering.py
│
├── database/
│   ├── db.py
│   ├── models.py
│   ├── schema.sql
│   ├── insert.py
│   └── queries/
│       ├── top_players.sql
│       ├── correlation.sql
│       └── undervalued.sql
│
├── analytics/
│   ├── correlation_analysis.py
│   ├── regression_analysis.py
│   ├── player_comparison.py
│   └── insights.py
│
├── visualization/
│   ├── scatter_plot.py
│   ├── heatmap.py
│   ├── dashboard.py
│   └── charts/
│
├── api/
│   ├── app.py
│   ├── routes/
│   └── services/
│
├── notebooks/
│   ├── exploratory_analysis.ipynb
│   └── testing.ipynb
│
├── logs/
│   ├── crawler.log
│   ├── etl.log
│   └── error.log
│
├── config/
│   ├── settings.py
│   └── database.yaml
│
├── tests/
│   ├── test_crawler.py
│   ├── test_mapper.py
│   └── test_database.py
│
├── requirements.txt
├── README.md
└── main.py


# Crawl dữ liệu từ trang web FBref 
Sử dụng thư viện SoccerData + Selenium Driver : pip install soccerdata selenium pandas 
About Player_Standard 
=> 4 tệp dữ liệu : 
Mics_stats : Các chỉ số phụ
playing time : Thời lượng thi đấu   
Shooying_stats : Cơ hội có bàn thắng
Standard_stats : Hiệu suất tổng quát

# Crawl dữ liệu từ trang web market value 
Sử dụng thư viện PlayWright + BeatifullSoup 





# Báo cáo 5 file dữ liệu đã clean
1. players_cleaned.csv
Đây là file dữ liệu chính từ nguồn transfermarkt.
Chứa thông tin cá nhân và giá trị thị trường cầu thủ.
Các cột chính:
player_name: tên cầu thủ
current_club: CLB hiện tại
position: vị trí thi đấu
age: tuổi
nationality: quốc tịch
market_value_eur: giá trị thị trường tính bằng EUR
height: chiều cao đã chuẩn hóa (cm)
Ý nghĩa: dùng để phân tích giá trị chuyển nhượng và so sánh cầu thủ theo club/độ tuổi/ chiều cao.
2. standard_stats_cleaned.csv
Đây là file hiệu suất tổng quát của cầu thủ từ nguồn FBref.
Các cột chính:
player_name
team
matches, starts, minutes, ninetys
goals, assists, goals_assists
non_penalty_goals
goals_per90, assists_per90, goals_assists_per90
Ý nghĩa: đánh giá hiệu suất tổng hợp của cầu thủ ở mùa giải, dùng để so sánh đóng góp tấn công và hiệu quả trơn tru.
3. shooting_stats_cleaned.csv
File này tập trung vào chỉ số dứt điểm và độ chính xác sút bóng từ FBref.
Các cột chính:
player_name
shots, shots_on_target, shot_accuracy
shots_per90, shots_on_target_per90
goals_per_shot, goals_per_shot_on_target
Ý nghĩa: đo lường khả năng dứt điểm, độ chính xác và hiệu suất chuyển hóa cơ hội thành bàn.
4. playing_time_cleaned.csv
File này chứa dữ liệu thời lượng thi đấu từ FBref.
Các cột chính:
player_name
matches, minutes
minutes_per_match
minute_percentage
ninetys
starts, subs
Ý nghĩa: cho biết cầu thủ được sử dụng nhiều ra sao, mức độ tin tưởng của huấn luyện viên, và khả năng duy trì thời gian thi đấu.
5. misc_stats_cleaned.csv
File này là các chỉ số phụ, đặc biệt là phòng ngự và kỷ luật.
Các cột chính:
player_name
yellow_cards, red_cards
fouls_committed, fouls_drawn
interceptions, tackles_won
Ý nghĩa: dùng để đánh giá mặt phòng ngự, khả năng thu hồi bóng và mức độ kỷ luật của cầu thủ.
Tổng kết
2 file đầu (players_cleaned.csv, standard_stats_cleaned.csv) là core dataset cho phân tích giá trị và hiệu suất.
3 file còn lại bổ sung các khía cạnh chuyên sâu: dứt điểm, thời gian thi đấu, và chỉ số phụ phòng ngự.
Khi làm báo cáo, có thể kết hợp các file này để xây dựng chỉ số toàn diện cho mỗi cầu thủ: value vs performance vs participation vs discipline.

# Ý nghĩa của các cột trong thư mục cleaned
# players_cleaned.csv
player_name: tên cầu thủ
current_club: câu lạc bộ hiện tại của cầu thủ
position: vị trí thi đấu chính
age: tuổi hoặc thông tin ngày sinh của cầu thủ
nationality: quốc tịch cầu thủ
market_value_eur: giá trị thị trường quy đổi sang EUR
height: chiều cao cầu thủ
preferred_foot: chân thuận của cầu thủ
joined_club: thời điểm gia nhập CLB hiện tại
previous_club: CLB trước đó của cầu thủ
player_url: đường dẫn hồ sơ cầu thủ từ nguồn dữ liệu
# standard_stats_cleaned.csv
player_name: tên cầu thủ
team: đội bóng cầu thủ thi đấu
matches: số trận đã thi đấu
starts: số trận đá chính
minutes: tổng số phút thi đấu
ninetys: số trận quy đổi theo 90 phút
goals: số bàn thắng
assists: số kiến tạo
goals_assists: tổng bàn thắng và kiến tạo
non_penalty_goals: số bàn không tính penalty
goals_per90: số bàn thắng trung bình mỗi 90 phút
assists_per90: số kiến tạo trung bình mỗi 90 phút
goals_assists_per90: tổng bàn thắng và kiến tạo trung bình mỗi 90 phút
# shooting_stats_cleaned.csv
player_name: tên cầu thủ
shots: tổng số cú sút
shots_on_target: số cú sút trúng đích
shot_accuracy: tỷ lệ sút trúng đích
shots_per90: số cú sút trung bình mỗi 90 phút
shots_on_target_per90: số cú sút trúng đích trung bình mỗi 90 phút
goals_per_shot: tỷ lệ chuyển hóa cú sút thành bàn thắng
goals_per_shot_on_target: tỷ lệ ghi bàn trên các cú sút trúng đích
# playing_time_cleaned.csv
player_name: tên cầu thủ
matches: số trận đã thi đấu
minutes: tổng số phút thi đấu
minutes_per_match: số phút trung bình mỗi trận
minute_percentage: tỷ lệ số phút thi đấu
ninetys: số trận quy đổi theo 90 phút
starts: số trận đá chính
subs: số lần vào sân từ ghế dự bị
# misc_stats_cleaned.csv
player_name: tên cầu thủ
yellow_cards: số thẻ vàng
red_cards: số thẻ đỏ
fouls_committed: số lần phạm lỗi
fouls_drawn: số lần bị đối phương phạm lỗi
interceptions: số lần cắt bóng
tackles_won: số pha tắc bóng thành công



# Gom nhóm lại với nhau không thể đánh giá một cầu thủ trên file output dữ liệu 

Xử lý Missing Values trong dữ liệu Football Analytics
Các cột tỷ lệ như standard_g_per_sot, standard_sot_pct, standard_g_per_sh xuất hiện giá trị thiếu do cầu thủ không có cú sút hoặc không có cú sút trúng đích.
→ Nhóm này được thay thế bằng 0 vì phù hợp với ý nghĩa nghiệp vụ bóng đá.
Các cột dạng thống kê liên tục như team_success_on_minus_off có số lượng thiếu rất nhỏ.
→ Dữ liệu được thay thế bằng median để giảm ảnh hưởng của outliers và giữ tính ổn định cho phân tích.
Các dòng dữ liệu thiếu quá nhiều thông tin hoặc cầu thủ có thời lượng thi đấu quá thấp được loại bỏ nhằm giảm nhiễu và tăng độ tin cậy cho mô hình phân tích tương quan.
Các cột hoàn toàn không có dữ liệu (100% null) được tự động xóa khỏi tập dữ liệu trước khi đưa vào pipeline phân tích.


# Merge Dữ liệu 
Đầu tiên : sử dụng chuẩn hóa dữ liệu (Normalize) -> Sau đó Mapping lại với nhau -> Ra một tệp Features  -> Scaling -> Áp dụng (K-Means ) để gom nhóm 



-> Cluster theo position riêng

Ví dụ:

FW clustering
MF clustering
DF clustering
Vì:
không thể dùng goals để đánh giá defender
Đây là insight:

rất “football analytics”.

raw_data
    ↓
cleaned
    ↓
mapping
    ↓
features
    ↓
PostgreSQL (Star Schema)
    ↓
analytics / KMeans / correlation
    ↓
dashboard

# BƯỚC FEATURES 
processed_data/mapped/fbref_merged.csv
processed_data/mapped/transfermarkt_mapped.csv
Pipeline đã làm:
merge inner on player_normalized
Ghép dữ liệu FBref và Transfermarkt bằng cột player_normalized, chỉ giữ các cầu thủ xuất hiện ở cả hai nguồn dữ liệu.
keep only analytics columns
Chỉ giữ lại các cột phục vụ phân tích như:
goals, assists, shots, minutes played, tackles, market value,...
remove unwanted columns
Xóa các cột không cần thiết hoặc không phục vụ phân tích:
URL, raw text, metadata dư thừa, cột trùng ý nghĩa,...
numeric conversion with pd.to_numeric(errors="coerce")
Chuyển các cột số về đúng kiểu numeric để tính toán thống kê và machine learning.
replace inf/-inf
Thay các giá trị vô cực (inf, -inf) phát sinh do phép chia cho 0 thành NaN để xử lý an toàn.
drop duplicate rows
Xóa các dòng dữ liệu bị trùng lặp để tránh ảnh hưởng kết quả phân tích.
drop missing market_value_eur
Loại bỏ cầu thủ không có giá trị thị trường vì đây là biến mục tiêu chính của bài toán tương quan.
create 7 new features
Tạo thêm các chỉ số tổng hợp như:
goal contribution
shot efficiency
defensive contribution
availability ratio
market value log
... giúp mô hình phân tích tốt hơn.
export final CSV
Xuất bộ dữ liệu cuối cùng ra file:
processed_data/features/player_features.csv
print summary, shape, missing values
In thông tin tổng quan dataset:
số dòng/cột
kiểu dữ liệu
số lượng missing values
preview dữ liệu đầu ra.



Final result:

text


rows: 336
columns: 37
missing values: 0
removed columns still present: <none>
New features đã có:

text


goal_contribution
goal_contribution_per90
shot_efficiency
defensive_contribution
availability_ratio
minutes_per_match
market_value_lo"# premier-league-etl-analytics-dashboard" 


# Mo ta hai luong crawler chinh

## 1. Luong crawler FBref - `crawler/fbref/player_stats.py`

File `player_stats.py` phu trach thu thap thong ke thi dau cua cau thu Premier League tu FBref thong qua thu vien `soccerdata`. Pipeline duoc cau hinh cho giai `ENG-Premier League` va mua `2024/2025`, sau do lan luot doc cac nhom thong ke `standard`, `shooting`, `keeper`, `playing_time` va `misc`. Moi bang du lieu sau khi crawl se duoc reset index, lam phang MultiIndex columns cua FBref thanh ten cot dang snake_case, xoa cac cot trung lap va luu rieng thanh cac file CSV trong `raw_data/fbref`.

Sau khi luu tung nhom thong ke, crawler tiep tuc ghep cac bang non-keeper gom `standard`, `shooting`, `playing_time` va `misc` bang outer join tren cac khoa `league`, `season`, `team`, `player`. Cach merge nay giup giu toi da ban ghi cau thu va han che mat du lieu khi mot so nhom thong ke bi thieu. Ket qua tong hop duoc xuat ra `player_all_stats_merged.csv`, con thong ke thu mon duoc luu rieng vao `keeper_full_stats.csv`. File nay dong vai tro la nguon du lieu hieu suat thi dau dau vao cho cac buoc clean, mapping, feature engineering va phan tich sau do.

## 2. Luong crawler Transfermarkt - `crawler/transfermarkt/market_value.py`

File `market_value.py` phu trach thu thap ho so cau thu va gia tri thi truong tu Transfermarkt. Pipeline su dung `Playwright` de mo trinh duyet Chromium voi persistent profile, luu/tai lai cookies, gan user-agent va mot so cau hinh stealth de han che bi chan boi Cloudflare. Moi lan truy cap trang deu co co che retry, timeout, random delay va xu ly truong hop can nguoi dung xac minh Cloudflare thu cong.

Luong crawl bat dau tu trang tong quan Premier League tren Transfermarkt de lay danh sach URL cua cac CLB. Sau do crawler di vao tung trang CLB, dung `BeautifulSoup` de parse danh sach cau thu va lay cac thong tin ban dau nhu `player_name`, `current_club`, `position`, `age`, `nationality`, `market_value` va `player_url`. Tiep theo, crawler truy cap tung trang ca nhan cau thu de bo sung cac truong chi tiet nhu `date_of_birth`, `height`, `preferred_foot`, `joined_club`, `contract_until`, `previous_club`, `highest_market_value` va chuan hoa `market_value` thanh `market_value_eur`. Du lieu duoc checkpoint dinh ky sau moi 20 cau thu va cuoi cung xuat ra file `raw_data/transfermarkt/market_value_raw_v2_2025.csv`, sap xep theo `market_value_eur` giam dan. Day la nguon du lieu chinh ve gia tri thi truong de ket hop voi thong ke FBref trong pipeline phan tich.
