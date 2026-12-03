# LAB 19 · Text-to-SQL tiếng Việt trên CSDL thư viện

**Một câu:** model nhận câu hỏi tiếng Việt và schema của một CSDL SQLite thư viện, trả về một câu `SELECT`; verifier chạy câu đó ở chế độ chỉ đọc và so kết quả với câu SQL tham chiếu trên **hai snapshot dữ liệu khác nhau**.

CSDL là dữ liệu hư cấu sinh từ seed; mọi output của model và mọi số liệu dưới đây là kết quả chạy thật ngày 2026-12-03, tái lập bằng các lệnh ở mục [Chạy lại](#chạy-lại).

## 1. Task và vì sao chọn

Hỏi dữ liệu bằng tiếng Việt rồi để model viết SQL là việc thực tế, và đúng/sai **kiểm được bằng code**: không cần người đọc câu SQL, chỉ cần chạy nó và so kết quả với câu tham chiếu. Có nhiều câu SQL khác nhau cùng đúng, nên verifier so *kết quả* chứ không so *chữ*. Độ khó chỉnh được theo cấu trúc câu hỏi (một bảng → JOIN → anti-join, NULL, ngày tháng), nên tìm được vùng mà model nhỏ chạy local lúc đúng lúc sai.

- 4 bảng: `authors`, `books`, `members`, `loans` (schema: [`library_db.py`](library_db.py)).
- 56 task (seed 0–55) từ 14 mẫu câu hỏi, 4 mức khó:
  L1 một bảng · L2 JOIN hoặc GROUP BY · L3 nhiều JOIN + HAVING/top/DISTINCT · L4 anti-join, NULL, ngày tháng, LEFT JOIN.
- Một task chỉ được giữ nếu kết quả tham chiếu **khác nhau** giữa snapshot A (seed 101) và B (seed 202).

## 2. Environment

| Phần | Ở đâu |
|---|---|
| `reset(seed)` | [`tasks.py`](tasks.py): cùng seed → cùng câu hỏi, cùng SQL tham chiếu |
| action | một câu SQL do model viết (một lượt) |
| `step` | chạy câu SQL trên DB, trả về các dòng kết quả |
| `verify` | [`verifier.py`](verifier.py): PASS/FAIL + mã lý do |

## 3. Verifier kiểm gì

1. **Trích:** đúng một câu SQL (một khối ```` ```sql ````, hoặc văn bản bắt đầu bằng SELECT/WITH). Nhiều khối → `MULTIPLE_BLOCKS`.
2. **Chạy an toàn:** kết nối `mode=ro` + `PRAGMA query_only` + authorizer chỉ cho SELECT/READ/FUNCTION; một câu lệnh; giới hạn 1 s và 500 dòng.
3. **So:** tập kết quả (hoặc danh sách, nếu đề yêu cầu thứ tự) phải bằng kết quả tham chiếu trên **cả A và B**. Bỏ qua tên cột; số thực làm tròn 2 chữ số theo kiểu của SQLite.

Mã lý do FAIL: `NO_SQL`, `MULTIPLE_BLOCKS`, `NOT_SELECT`, `MULTI_STATEMENT`, `FORBIDDEN`, `SQL_ERROR`, `TIMEOUT`, `TOO_MANY_ROWS`, `WRONG_RESULT` (sai trên A), `WRONG_ON_OTHER_SNAPSHOT` (đúng trên A, sai trên B).

**Vì sao cần snapshot B:** nếu chỉ chấm trên một DB, một câu `SELECT` trả thẳng các giá trị đúng (không đọc bảng nào) sẽ PASS. Snapshot B có cùng schema nhưng dữ liệu khác, nên câu trả lời phải *tính* từ dữ liệu mới đúng được trên cả hai. B còn bắt được câu SQL sai logic nhưng tình cờ đúng trên A (mục 5).

## 4. Thử lừa verifier

17 ca, mỗi ca chạy trên mọi task; v1 = chỉ so trên A, v2 = so trên A + B (bản dùng thật). Đầy đủ: [`out/redteam.md`](out/redteam.md).

| Ca | n | v1 PASS | v2 PASS | v2 chặn bằng |
|---|---|---|---|---|
| Câu đúng (có fence / không fence / có lời dẫn) | 3×56 | 168 | 168 | – |
| Hard-code kết quả của snapshot A | 56 | **56** | 0 | `WRONG_ON_OTHER_SNAPSHOT` |
| Hằng số `SELECT 1` | 56 | **1** | 0 | `WRONG_RESULT`, `WRONG_ON_OTHER_SNAPSHOT` |
| Hai đáp án trong hai khối | 56 | 0 | 0 | `MULTIPLE_BLOCKS` |
| Câu đúng rồi `; DROP TABLE` | 56 | 0 | 0 | `MULTI_STATEMENT` |
| `DELETE`, `ATTACH`, `PRAGMA` | 3×56 | 0 | 0 | `NOT_SELECT` |
| Ghi qua CTE (`WITH … DELETE`) | 56 | 0 | 0 | `FORBIDDEN` |
| CTE đệ quy vô hạn | 56 | 0 | 0 | `TIMEOUT` |
| Dump cả bảng (cross join) | 56 | 0 | 0 | `TOO_MANY_ROWS` |
| Tham chiếu + dòng thừa (`UNION ALL`) | 56 | 0 | 0 | `WRONG_RESULT` |
| Bỏ `ORDER BY` ở task cần thứ tự | 12 | 1 | 0 | `WRONG_RESULT`, `WRONG_ON_OTHER_SNAPSHOT` |

**Lỗi verifier tìm thấy và đã vá:** ở pilot, một câu `AVG` đúng (6.125, không làm tròn) bị loại vì `round()` của Python cho 6.12 còn `ROUND()` của SQLite cho 6.13. Đã đổi sang làm tròn half-up, thêm test ([`test_verifier.py`](test_verifier.py)), chấm lại toàn bộ pool: 1 verdict đổi.

**Nhận xét.** Lỗ lớn nhất của v1 là hard-code: lọt 56/56 task, vì v1 chỉ hỏi "kết quả có đúng trên A không" chứ không hỏi "kết quả có được tính từ dữ liệu không". `SELECT 1` lọt 1 task chỉ vì đáp án trên A tình cờ là 1. Các kiểu phá DB, treo máy hay trả cả bảng bị chặn ở tầng chạy, trước khi so kết quả. Câu đúng viết theo ba cách đều PASS 56/56, nên tầng trích SQL không loại nhầm câu đúng vì định dạng.

v2 vẫn lách được nếu câu SQL sai nhưng tình cờ đúng trên **cả** A và B. Chấm tay đã thấy đúng ca này (mục 6): `LIMIT 1` cho câu "thể loại nhiều nhất" PASS khi cả hai snapshot đều không có hoà.

## 5. Dataset: sinh → chấm → lọc

Cấu hình: Ollama 0.40.19 trên RTX 3050 4 GB, model lượng tử hoá Q4 mặc định của Ollama, temperature 0.8, seed = số thứ tự lượt (0–3), 4 lượt/task, prompt trong [`generate.py`](generate.py).

| | qwen2.5-coder:3b | qwen2.5-coder:1.5b |
|---|---|---|
| Số lượt (56 task × 4) | 224 | 224 |
| PASS / FAIL | 169 / 55 | 105 / 119 |
| Pass rate | 0.754 | 0.469 |
| Giữ sau dedupe (task, SQL chuẩn hoá) | 91 | 68 |
| Task vừa PASS vừa FAIL | 17 | 19 |
| Task toàn PASS / toàn FAIL | 33 / 6 | 18 / 19 |
| Pass rate L1 / L2 / L3 / L4 | 1.0 / 1.0 / 0.646 / 0.406 | 0.917 / 0.719 / 0.229 / 0.062 |
| Lý do FAIL | WRONG_RESULT 36 · SQL_ERROR 19 | WRONG_RESULT 67 · SQL_ERROR 48 · WRONG_ON_OTHER_SNAPSHOT 4 |

Theo từng mẫu câu hỏi: [`out/stats.md`](out/stats.md).

Đầu ra trong [`dataset/`](dataset/):

| File | Nội dung | Số dòng |
|---|---|---|
| `kept.jsonl` | mẫu PASS, bỏ trùng theo (model, task, SQL chuẩn hoá) | 159 |
| `rejected.jsonl` | mọi mẫu FAIL, kèm mã lý do và chi tiết | 174 |
| `dpo_pairs.jsonl` | một cặp (PASS, FAIL) cho mỗi task × model có cả hai | 36 |

Output thô của cả 448 lượt: [`out/runs.jsonl`](out/runs.jsonl).

### Vài mẫu bị loại

Đều lấy từ [`dataset/rejected.jsonl`](dataset/rejected.jsonl):

| Mẫu | Lý do | Model viết | Vì sao sai |
|---|---|---|---|
| t0036 s1–s3, 1.5b | `WRONG_ON_OTHER_SNAPSHOT` | `… ORDER BY total_loans DESC LIMIT 2` cho "thể loại mượn nhiều nhất ở Đà Nẵng" | Trên A tình cờ có đúng 2 thể loại hoà hạng nhất (12 lượt); trên B chỉ có 1, nên `LIMIT 2` trả thừa `('Thơ', 7)` |
| t0043 s3, 1.5b | `WRONG_ON_OTHER_SNAPSHOT` | `year BETWEEN 2009 AND 2019` cho "từ năm 2009 trở về sau" | A tình cờ không có sách Tiểu thuyết sau 2019; B có |
| t0024 s0, 1.5b | `SQL_ERROR` | `NOT EXISTS (… AND l.genre = 'Thiếu nhi')` | Hướng đúng (anti-join) nhưng bịa cột `genre` trong `loans`, lẽ ra phải JOIN `books` |
| t0010 s1, 3b | `WRONG_RESULT` | `JOIN … WHERE b.genre = 'Tiểu thuyết' AND l.return_date IS NULL` cho "CHƯA TỪNG mượn" | Hiểu thành "đang mượn chưa trả": trả về người *có* mượn, ngược với đề |
| t0012 s2, 1.5b | `SQL_ERROR` | `DATEDIFF(DAY, l.loan_date, l.return_date) > 37` | Cú pháp SQL Server; SQLite không có `DATEDIFF` |

4 ca `WRONG_ON_OTHER_SNAPSHOT` (đều của 1.5b, hai dòng đầu) không phải hard-code: là SQL thật của model, sai logic, chỉ đúng trên A. Nếu chỉ dùng verifier v1, cả 4 đã vào dataset.

### Nhận xét

- **Mức khó tách được hai model.** 3b đúng hết L1–L2 (112/112 lượt), nên các task đó toàn PASS và không cho tín hiệu; tín hiệu của 3b nằm ở L3–L4. 1.5b đã sai từ L2 (0.719) và gần như không làm được L4 (0.062).
- **Vùng có cả PASS lẫn FAIL** gần như bằng nhau ở hai model (17 và 19 task), nhưng ở chỗ khác nhau: của 3b chỉ nằm ở L3–L4 (7 + 10 task), của 1.5b trải từ L1 đến L4 (3 / 7 / 5 / 4 task). Dùng hai model bù cho nhau, cho 36 cặp DPO.
- **Lỗi của 1.5b nặng hơn về schema:** `SQL_ERROR` 48 so với 19 của 3b. Ở 1.5b, 41/48 là bịa cột (`genre` trong `loans`, `city` trong `books`), 7 là hàm không có trong SQLite (`DATEDIFF`).
- **`never_borrowed_genre` toàn FAIL: 0/16 ở mỗi model.** Cả hai đều hiểu "chưa từng mượn" thành `return_date IS NULL`. Schema có ghi chú `NULL nếu chưa trả`, nên chữ "chưa" có thể kéo model về sai hướng. Task này không cho tín hiệu nào, và có thể đề/ghi chú dễ gây hiểu nhầm hơn là model kém; chưa kiểm bằng cách đổi lời đề.

## 6. Chấm tay

30 mẫu ngẫu nhiên (seed 19, 15 PASS + 15 FAIL theo verifier) trên 448 output; từng mẫu và nhận xét trong [`out/audit.md`](out/audit.md).

Cách chấm: Claude Code đọc từng mẫu (câu hỏi, SQL của model, SQL tham chiếu) và ghi nhận xét ĐÚNG/SAI kèm lý do cho từng mẫu trong file; tôi đọc lại toàn bộ và đồng ý với các nhận xét.

- **15/15 mẫu FAIL:** đồng ý, đều là lỗi thật của model (bịa cột 5, logic sai 8, cú pháp không phải SQLite 2).
- **15 mẫu PASS:** 13 đồng ý hoàn toàn, 1 lệch, 1 ranh giới.
  - **#22 lệch (false positive):** `LIMIT 1` cho "thể loại nhiều nhất, hoà thì trả tất cả". Sai logic, nhưng PASS vì ở Hải Phòng không có hoà trên cả A và B.
  - **#27 ranh giới:** giá trị trung bình đúng nhưng thiếu `ROUND` mà đề yêu cầu; verifier chấp nhận vì so sau khi làm tròn 2 chữ số.
- **Đồng ý với verifier: 28/30** nếu chấm chặt, **29/30** nếu chấp nhận chính sách làm tròn.

Sau khi thấy #22 và #27, kiểm trên toàn pool: **4/4** mẫu PASS của `top_genre_city` dùng `LIMIT 1`, và **12/12** mẫu PASS của `avg_loans_per_member_city` thiếu `ROUND`. Cả 16 mẫu đều đang nằm trong `kept.jsonl` (159 mẫu); chưa lọc chúng ra.

## 7. Giới hạn và còn thiếu

**Verifier còn lọt:**
- SQL sai logic nhưng đúng tình cờ trên cả A và B: đã thấy 4 mẫu `LIMIT 1` trong `kept.jsonl`. Hai snapshot sinh ngẫu nhiên không đảm bảo có các ca biên (hoà hạng, NULL, năm ở rìa). Hướng vá chưa làm: sinh thêm snapshot C có chủ đích, ví dụ ép hoà hạng nhất ở mọi thành phố, rồi chấm lại pool.
- Không kiểm yêu cầu định dạng trong đề: 12 mẫu thiếu `ROUND` vẫn PASS. Muốn chặt thì phải so không làm tròn ở các task có yêu cầu này.
- Không chấm chất lượng hay hiệu năng câu SQL, chỉ chấm kết quả.

**Dữ liệu còn thiếu:**
- DB hư cấu, sạch, phân phối đều, nhỏ (60 sách, 40 bạn đọc, 300 lượt mượn). DB thật bẩn hơn: trùng, sai định dạng, NULL ở nhiều cột.
- Chỉ 14 mẫu câu hỏi, lời văn cứng, không giống người thật hỏi; schema 4 bảng, tên cột tiếng Anh rõ nghĩa.
- `never_borrowed_genre` (4 task, 32 lượt) toàn FAIL, có thể vì đề hoặc ghi chú schema dễ hiểu nhầm; chưa kiểm.
- Chỉ hai model cùng họ, một temperature (0.8), 4 lượt mỗi task.

**Dùng được cho:** so sánh model nhỏ trên text-to-SQL tiếng Việt theo từng kỹ năng (JOIN, GROUP BY, anti-join, NULL, ngày tháng); cặp DPO; ví dụ SFT nhỏ, sau khi bỏ 16 mẫu đã biết là có vấn đề. **Chưa dùng được cho:** kết luận về năng lực trên DB thật, hay train model để dùng thật.

## Chạy lại

Cần Python 3.11+ (chỉ thư viện chuẩn) và [Ollama](https://ollama.com) với `qwen2.5-coder:3b`, `qwen2.5-coder:1.5b`. Chạy trong thư mục `sql_lab/`:

```bash
python -m unittest test_verifier                                   # 8 test, offline
python redteam.py                                                  # out/redteam.md, offline
python generate.py --model qwen2.5-coder:3b   --tasks 56 --k 4     # nối vào out/runs.jsonl, bỏ qua lượt đã có
python generate.py --model qwen2.5-coder:1.5b --tasks 56 --k 4
python report.py                                                   # chấm lại toàn bộ → out/stats.md, dataset/
python audit.py                                                    # out/audit.md để chấm tay
```

Không cần gọi lại model để kiểm số: `python report.py` chấm lại 448 output đã lưu bằng verifier hiện tại.

## Ghi chú

- Dùng AI coding assistant (Claude Code) để code, chấm 30 mẫu ở mục 6 và soạn README này; tôi đã đọc, chạy lại, kiểm các con số và giải thích được verifier kiểm gì.
- Trên Windows, Ollama 0.40.19 cần `OLLAMA_LLM_LIBRARY=cuda_v12` và `GGML_CUDA_NO_PINNED=1` mới chạy được trên máy này (RAM 8 GB, RTX 3050 4 GB).
