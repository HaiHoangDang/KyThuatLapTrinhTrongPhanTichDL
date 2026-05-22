
Đã map lại và xuất ra file tên khác, không ghi đè file cũ.

Mình đã thêm script mới:

etl/enhanced_mapping.py

Và tạo 3 file mới:

processed_data/mapped/player_fbref_enhanced_mapped.csv
processed_data/mapped/player_mapping_enhanced_audit.csv
processed_data/features/player_features_with_player_id.csv
Quy Trình Mapping Mới

Luồng mới là:

player_fbref_final_mapped.csv
+
player_mapping_final_mapped.csv
↓
normalize tên nâng cao
↓
match exact name trước
↓
nếu không match thì fuzzy match nhẹ
↓
tính match_score
↓
gắn mapping_status + manual_review_required
↓
xuất file mapped mới
↓
tạo lại player_features có player_id
Cụ thể:

Chuẩn hóa tên cầu thủ:
Bukayo Saka       -> bukayo_saka
Christian Nørgaard -> christian_norgaard
Có xử lý:

lowercase
strip spaces
remove accents
replace special characters bằng _
collapse duplicated _
Chuẩn hóa club để hỗ trợ kiểm tra match:
Arsenal FC -> arsenal
Arsenal    -> arsenal
Match theo thứ tự:
Exact match:
player_key_fbref == player_key_transfermarkt

Fuzzy match:
nếu exact không có, dùng similarity score >= 0.88
Tính match_score dựa trên:
75% name similarity
15% club similarity
10% age similarity
Gắn trạng thái mapping:
exact_name
exact_name_review
fuzzy_name_review
unmatched
Gắn cờ:
manual_review_required = True / False
Kết Quả Mapping

Kết quả chạy hiện tại:

FBref rows: 544
Mapped rows with player_id: 346
Manual review rows: 274
Enhanced features shape: 339 rows x 46 columns
Phân bố trạng thái:

exact_name: 270
exact_name_review: 72
fuzzy_name_review: 4
unmatched: 198
File Quan Trọng Nhất

File dùng tiếp cho PostgreSQL Star Schema / analytics nên dùng là:

processed_data/features/player_features_with_player_id.csv
File này đã có thêm:

player_id
source_player_name_fbref
source_player_name_transfermarkt
current_club
position
nationality
mapping_status
match_score
manual_review_required
Ví dụ:

player_id = 2
player = Bukayo Saka
team = Arsenal
current_club = Arsenal FC
market_value_eur = 150000000
mapping_status = exact_name
match_score = 1.0
manual_review_required = False
File Audit Để Kiểm Tra Mapping

File này dùng để kiểm tra các case rủi ro:

processed_data/mapped/player_mapping_enhanced_audit.csv
Nó cho biết mỗi dòng FBref match với ai bên Transfermarkt:

source_player_name_fbref
source_player_name_transfermarkt
team
current_club
nation
nationality
pos
position
match_score
mapping_status
manual_review_required
Ví dụ case cần review:

Christian Nørgaard
FBref team: Arsenal
Transfermarkt club: Brentford FC
mapping_status: exact_name_review
manual_review_required: True
Tức là tên match đúng, nhưng club đang lệch nên cần kiểm tra thủ công. Đây chính là lý do bản mapping mới tốt hơn bản cũ: nó không chỉ nối dữ liệu, mà còn cho biết độ tin cậy của việc nối.


Edited enhanced_mapping.py
+319
-0
Undo
Review
Details




9:37 AM
Cột match_core là như thế nào 
9:48 AM

match_score là điểm tin cậy của việc mapping cầu thủ giữa FBref và Transfermarkt.

Nói đơn giản:

match_score càng gần 1.0 -> match càng đáng tin
match_score càng gần 0.0 -> match càng không đáng tin
Trong bản mình làm, match_score được tính từ 3 yếu tố:

75% độ giống tên cầu thủ
15% độ giống club/team
10% độ giống age
Công thức:

match_score =
    name_similarity * 0.75
  + club_similarity * 0.15
  + age_similarity  * 0.10
Ví dụ tốt:

FBref: Bukayo Saka, Arsenal, age 24
Transfermarkt: Bukayo Saka, Arsenal FC, age 23/24

name_similarity = 1.0
club_similarity = 1.0
age_similarity = 1.0

match_score = 1.0
Tức là match rất chắc.

Ví dụ cần kiểm tra:

FBref: Christian Nørgaard, Arsenal
Transfermarkt: Christian Nørgaard, Brentford FC

name_similarity = 1.0
club_similarity thấp
age_similarity đúng

match_score = 0.9062
Tên đúng nhưng club lệch, nên:

mapping_status = exact_name_review
manual_review_required = True
Ý nghĩa thực tế:

match_score >= 0.92
thường là match ổn.

match_score < 0.92
nên review thủ công.

match_score = 0
là không match được.

Lưu ý nhỏ: bạn viết match_core, nhưng tên cột đúng trong file là:

match_score




9:48 AM
manual_review_required: True cột này là sao ?? 
9:49 AM


manual_review_required nghĩa là:

Dòng mapping này cần con người kiểm tra lại.
Nếu:

manual_review_required = False
thì hệ thống tin rằng mapping khá chắc.

Ví dụ:

FBref: Bukayo Saka - Arsenal
Transfermarkt: Bukayo Saka - Arsenal FC
match_score: 1.0
manual_review_required: False
Match này ổn.

Nếu:

manual_review_required = True
thì dòng đó có rủi ro mapping sai hoặc chưa đủ chắc.

Ví dụ:

FBref: Christian Nørgaard - Arsenal
Transfermarkt: Christian Nørgaard - Brentford FC
match_score: 0.9062
manual_review_required: True
Tên giống nhau, nhưng club khác nhau, nên cần kiểm tra lại.

Trong script hiện tại, mình set manual_review_required = True khi:

match_score < 0.92
hoặc match bằng fuzzy name.

Các trường hợp thường bị True:

- tên giống nhưng club khác
- tên có dấu/ký tự đặc biệt
- tên gần giống nhưng không giống hoàn toàn
- thiếu tuổi hoặc tuổi lệch
- không tìm thấy cầu thủ tương ứng
Nói ngắn gọn:

manual_review_required = True
không có nghĩa là sai chắc, mà là cần kiểm tra trước khi dùng làm dữ liệu chuẩn.