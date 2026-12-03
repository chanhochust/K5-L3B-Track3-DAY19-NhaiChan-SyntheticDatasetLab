# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `NhaiChan`
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): repo này, thư mục [`sql_lab/`](sql_lab/) (đọc [`sql_lab/README.md`](sql_lab/README.md) trước)
- Task nhóm chọn: Text-to-SQL tiếng Việt trên một CSDL SQLite thư viện (hư cấu); verifier chạy câu SQL của model ở chế độ chỉ đọc và so kết quả với câu SQL tham chiếu trên hai snapshot dữ liệu khác nhau

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Trần Thị Nhài | 2A202603911 | Environment, Verifier, Dataset và README (làm cá nhân) |
|   2 |           |      |     |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## TranThiNhai-2A202603911

### Phần việc phụ trách

Cả hai phần (làm cá nhân).

- Phần 1, environment: [`sql_lab/library_db.py`](sql_lab/library_db.py) (DB thư viện, snapshot A/B), [`sql_lab/tasks.py`](sql_lab/tasks.py) (`reset(seed)`, 14 mẫu câu hỏi, 4 mức khó).
- Phần 1, verifier: [`sql_lab/verifier.py`](sql_lab/verifier.py), [`sql_lab/redteam.py`](sql_lab/redteam.py), [`sql_lab/test_verifier.py`](sql_lab/test_verifier.py).
- Phần 2, sinh → chấm → lọc: [`sql_lab/generate.py`](sql_lab/generate.py) (Ollama, local), [`sql_lab/report.py`](sql_lab/report.py), chấm tay: [`sql_lab/audit.py`](sql_lab/audit.py) → [`sql_lab/out/audit.md`](sql_lab/out/audit.md).

### Đóng góp cụ thể

- Task: câu hỏi tiếng Việt về CSDL thư viện (tác giả, sách, bạn đọc, lượt mượn), model trả về một câu SELECT. 56 task (seed 0–55); mỗi task chỉ được giữ nếu kết quả tham chiếu khác nhau giữa snapshot A và B.
- Verifier kiểm: đúng một câu SQL (không nhiều khối, không nhiều câu lệnh), chỉ SELECT/WITH; chạy trên kết nối chỉ đọc có authorizer (chặn ghi, ATTACH, PRAGMA), giới hạn 1 s và 500 dòng; so tập kết quả (hoặc danh sách nếu đề yêu cầu thứ tự) với câu tham chiếu trên **cả hai snapshot**. Mỗi FAIL có mã lý do.
- Ca đã thử lừa (chi tiết: [`sql_lab/out/redteam.md`](sql_lab/out/redteam.md)): trả về hằng số là kết quả đúng của snapshot A lọt qua verifier chỉ chấm A ở 56/56 task; bản chấm A + B chặn 56/56. Các ca DROP, DELETE qua CTE, nhiều đáp án, vòng lặp vô hạn, dump cả bảng đều bị chặn.
- Lỗi verifier tự tìm ra khi đọc tay các FAIL ở pilot: làm tròn bằng Python (6.125 → 6.12) lệch với `ROUND()` của SQLite (6.13) nên một đáp án đúng bị loại. Đã vá, thêm test, chấm lại toàn bộ pool (1 verdict đổi).
- Dataset: sinh 448 lượt (56 task × 4 lượt × 2 model: qwen2.5-coder:3b và 1.5b, chạy local bằng Ollama). PASS 274 (3b 169, 1.5b 105); giữ 159 mẫu sau dedupe; loại 174 mẫu (WRONG_RESULT 103, SQL_ERROR 67, WRONG_ON_OTHER_SNAPSHOT 4); 36 cặp DPO. Chấm tay 30 mẫu ngẫu nhiên: đồng ý với verifier 28/30 nếu chấm chặt (1 false positive `LIMIT 1`, 1 ca thiếu `ROUND`).
- Dùng AI coding assistant (Claude Code) để viết code; tôi đọc, chạy và giải thích được verifier kiểm gì.

### Bằng chứng

- Code và kết quả: thư mục [`sql_lab/`](sql_lab/); mã commit: <!-- điền sau khi commit -->
- Chạy lại (từ `sql_lab/`, cần Ollama và model `qwen2.5-coder:3b`, `qwen2.5-coder:1.5b`):
  - `python -m unittest test_verifier` (offline, không cần model)
  - `python redteam.py` (offline)
  - `python generate.py --model qwen2.5-coder:3b --tasks 56 --k 4` và tương tự với `qwen2.5-coder:1.5b`
  - `python report.py` → `out/stats.md`, `dataset/kept.jsonl`, `dataset/rejected.jsonl`, `dataset/dpo_pairs.jsonl`
- Mọi output thô của model nằm trong `sql_lab/out/runs.jsonl`, nên chấm lại được bằng verifier hiện tại mà không cần gọi lại model.
- Tình trạng: mọi bước đã chạy. Chưa làm: snapshot C có chủ đích để chặn SQL đúng tình cờ (đã biết 4 mẫu `LIMIT 1` trong `kept.jsonl`), và chưa thử đổi lời đề `never_borrowed_genre`. Cả hai ghi trong README mục 7.
