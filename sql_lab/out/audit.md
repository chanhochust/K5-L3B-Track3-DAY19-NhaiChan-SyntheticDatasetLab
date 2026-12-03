# Chấm tay verifier

30 mẫu ngẫu nhiên (seed 19, 15 PASS + 15 FAIL theo verifier) trên tổng 448 output.
Đọc câu hỏi và SQL, tự quyết ĐÚNG/SAI trước khi mở phần verifier. Có thể chạy SQL trên `data/library_A.db` để kiểm.

## 1. t0036 · s1 · qwen2.5-coder:3b · L3 top_genre_city

**Câu hỏi:** Thể loại nào được bạn đọc ở thành phố 'Đà Nẵng' mượn nhiều lượt nhất? Trả về hai cột: genre, số lượt mượn. Nếu nhiều thể loại bằng nhau ở vị trí cao nhất, trả về tất cả.

```sql
SELECT b.genre, COUNT(*) AS loan_count
FROM books b
JOIN loans l ON b.book_id = l.book_id
JOIN members m ON l.member_id = m.member_id
WHERE m.city = 'Đà Nẵng'
GROUP BY b.genre
ORDER BY loan_count DESC
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: trả mọi thể loại, không lọc thể loại đứng đầu. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [('Tiểu thuyết', 12), ('Lịch sử', 12), ('Thơ', 8)]... want [('Lịch sử', 12), ('Tiểu thuyết', 12)]...

Tham chiếu:
```sql
WITH g AS (SELECT b.genre, COUNT(*) AS n FROM loans l JOIN books b ON b.book_id = l.book_id JOIN members m ON m.member_id = l.member_id WHERE m.city = 'Đà Nẵng' GROUP BY b.genre) SELECT genre, n FROM g WHERE n = (SELECT MAX(n) FROM g)
```
</details>

## 2. t0024 · s3 · qwen2.5-coder:3b · L4 never_borrowed_genre

**Câu hỏi:** Liệt kê name của các bạn đọc ở thành phố 'TP.HCM' CHƯA TỪNG mượn sách thể loại 'Thiếu nhi' nào. Trả về một cột name.

```sql
SELECT DISTINCT m.name
FROM members m
JOIN loans l ON m.member_id = l.member_id
JOIN books b ON l.book_id = b.book_id
WHERE m.city = 'TP.HCM' AND b.genre = 'Thiếu nhi' AND l.return_date IS NULL
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: hiểu 'chưa từng mượn' thành 'mượn chưa trả' (return_date IS NULL). Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [('Nguyễn Minh Linh',), ('Huỳnh Thu Long',)]... want [('Lê Minh Hải',)]...

Tham chiếu:
```sql
SELECT m.name FROM members m WHERE m.city = 'TP.HCM' AND m.member_id NOT IN (SELECT l.member_id FROM loans l JOIN books b ON b.book_id = l.book_id WHERE b.genre = 'Thiếu nhi')
```
</details>

## 3. t0047 · s0 · qwen2.5-coder:3b · L2 loans_city

**Câu hỏi:** Có tổng cộng bao nhiêu lượt mượn do bạn đọc ở thành phố 'Đà Nẵng' thực hiện?

```sql
SELECT COUNT(*) FROM loans AS T1 INNER JOIN members AS T2 ON T1.member_id = T2.member_id WHERE T2.city = 'Đà Nẵng'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG: JOIN loans–members, lọc city, đếm. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM loans l JOIN members m ON m.member_id = l.member_id WHERE m.city = 'Đà Nẵng'
```
</details>

## 4. t0001 · s2 · qwen2.5-coder:3b · L1 titles_genre_year

**Câu hỏi:** Liệt kê title của các sách thể loại 'Khoa học' xuất bản từ năm 2018 trở về sau. Trả về một cột title, sắp xếp theo year tăng dần, cùng năm thì theo title tăng dần.

```sql
SELECT title FROM books WHERE genre = 'Khoa học' AND year >= 2018 ORDER BY year ASC, title ASC
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG: lọc genre, year >= 2018, ORDER BY year, title. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT title FROM books WHERE genre = 'Khoa học' AND year >= 2018 ORDER BY year, title
```
</details>

## 5. t0016 · s3 · qwen2.5-coder:3b · L1 members_city_joined

**Câu hỏi:** Có bao nhiêu bạn đọc ở thành phố 'Đà Nẵng' tham gia thư viện trước năm 2020 (join_year < 2020)?

```sql
SELECT COUNT(member_id) FROM members WHERE city = 'Đà Nẵng' AND join_year < 2020
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG: COUNT(member_id) tương đương COUNT(*) vì khoá chính không NULL. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM members WHERE city = 'Đà Nẵng' AND join_year < 2020
```
</details>

## 6. t0051 · s3 · qwen2.5-coder:1.5b · L3 distinct_borrowers

**Câu hỏi:** Có bao nhiêu bạn đọc khác nhau đã mượn ít nhất một sách thể loại 'Khoa học'?

```sql
SELECT COUNT(DISTINCT m.member_id) 
FROM members m 
JOIN loans l ON m.member_id = l.member_id 
JOIN books b ON l.book_id = b.book_id 
WHERE b.genre = 'Khoa học' 
GROUP BY m.member_id 
HAVING COUNT(b.book_id) > 0
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: GROUP BY member_id nên trả một dòng 1 cho mỗi bạn đọc, không phải một số tổng. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [(1,), (1,), (1,)]... want [(34,)]...

Tham chiếu:
```sql
SELECT COUNT(DISTINCT l.member_id) FROM loans l JOIN books b ON b.book_id = l.book_id WHERE b.genre = 'Khoa học'
```
</details>

## 7. t0031 · s1 · qwen2.5-coder:3b · L2 books_by_author

**Câu hỏi:** Tác giả 'Trần Minh Khang' có bao nhiêu đầu sách trong thư viện?

```sql
SELECT COUNT(*) FROM books AS b
JOIN authors AS a ON b.author_id = a.author_id
WHERE a.name = 'Trần Minh Khang'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM books b JOIN authors a ON a.author_id = b.author_id WHERE a.name = 'Trần Minh Khang'
```
</details>

## 8. t0046 · s2 · qwen2.5-coder:1.5b · L2 copies_per_genre

**Câu hỏi:** Với các sách xuất bản từ năm 1997 trở về sau, mỗi thể loại có tổng bao nhiêu bản (tổng copies)? Trả về hai cột: genre, tổng copies.

```sql
SELECT genre, SUM(copies) FROM books WHERE year >= 1997 GROUP BY genre
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG: trùng câu tham chiếu. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT genre, SUM(copies) FROM books WHERE year >= 1997 GROUP BY genre
```
</details>

## 9. t0047 · s2 · qwen2.5-coder:1.5b · L2 loans_city

**Câu hỏi:** Có tổng cộng bao nhiêu lượt mượn do bạn đọc ở thành phố 'Đà Nẵng' thực hiện?

```sql
SELECT SUM(copies) FROM loans WHERE member_id IN (
  SELECT member_id FROM members WHERE city = 'Đà Nẵng'
)
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: SUM(copies) trên bảng loans (không có cột copies), lẽ ra COUNT(*). Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL SQL_ERROR no such column: copies

Tham chiếu:
```sql
SELECT COUNT(*) FROM loans l JOIN members m ON m.member_id = l.member_id WHERE m.city = 'Đà Nẵng'
```
</details>

## 10. t0043 · s1 · qwen2.5-coder:3b · L1 titles_genre_year

**Câu hỏi:** Liệt kê title của các sách thể loại 'Tiểu thuyết' xuất bản từ năm 2009 trở về sau. Trả về một cột title, sắp xếp theo year tăng dần, cùng năm thì theo title tăng dần.

```sql
SELECT title FROM books WHERE genre = 'Tiểu thuyết' AND year >= 2009 ORDER BY year, title ASC
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT title FROM books WHERE genre = 'Tiểu thuyết' AND year >= 2009 ORDER BY year, title
```
</details>

## 11. t0018 · s1 · qwen2.5-coder:3b · L2 copies_per_genre

**Câu hỏi:** Với các sách xuất bản từ năm 2000 trở về sau, mỗi thể loại có tổng bao nhiêu bản (tổng copies)? Trả về hai cột: genre, tổng copies.

```sql
SELECT genre, SUM(copies) AS total_copies
FROM books
WHERE year >= 2000
GROUP BY genre
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG: alias cột không ảnh hưởng. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT genre, SUM(copies) FROM books WHERE year >= 2000 GROUP BY genre
```
</details>

## 12. t0012 · s2 · qwen2.5-coder:1.5b · L4 late_returns

**Câu hỏi:** Liệt kê các lượt mượn đã trả và trả sau hơn 37 ngày (số ngày từ loan_date đến return_date > 37). Trả về hai cột: title của sách, name của bạn đọc; sắp xếp theo title rồi name tăng dần.

```sql
SELECT b.title, m.name 
FROM books b 
JOIN loans l ON b.book_id = l.book_id 
JOIN members m ON l.member_id = m.member_id 
WHERE DATEDIFF(DAY, l.loan_date, l.return_date) > 37 
ORDER BY b.title, m.name ASC
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: DATEDIFF(DAY, ...) là cú pháp SQL Server, SQLite không có. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL SQL_ERROR no such column: DAY

Tham chiếu:
```sql
SELECT b.title, m.name FROM loans l JOIN books b ON b.book_id = l.book_id JOIN members m ON m.member_id = l.member_id WHERE l.return_date IS NOT NULL AND julianday(l.return_date) - julianday(l.loan_date) > 37 ORDER BY b.title, m.name
```
</details>

## 13. t0002 · s1 · qwen2.5-coder:1.5b · L1 members_city_joined

**Câu hỏi:** Có bao nhiêu bạn đọc ở thành phố 'Hà Nội' tham gia thư viện trước năm 2017 (join_year < 2017)?

```sql
SELECT COUNT(member_id) 
FROM members 
WHERE city = 'Hà Nội' AND join_year < 2017
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM members WHERE city = 'Hà Nội' AND join_year < 2017
```
</details>

## 14. t0036 · s3 · qwen2.5-coder:3b · L3 top_genre_city

**Câu hỏi:** Thể loại nào được bạn đọc ở thành phố 'Đà Nẵng' mượn nhiều lượt nhất? Trả về hai cột: genre, số lượt mượn. Nếu nhiều thể loại bằng nhau ở vị trí cao nhất, trả về tất cả.

```sql
SELECT b.genre, COUNT(l.loan_id) AS loan_count
FROM books b
JOIN loans l ON b.book_id = l.book_id
JOIN members m ON l.member_id = m.member_id
WHERE m.city = 'Đà Nẵng'
GROUP BY b.genre
ORDER BY loan_count DESC
LIMIT 1
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: LIMIT 1 bỏ mất thể loại hoà hạng nhất (đề yêu cầu trả tất cả). Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [('Tiểu thuyết', 12)]... want [('Lịch sử', 12), ('Tiểu thuyết', 12)]...

Tham chiếu:
```sql
WITH g AS (SELECT b.genre, COUNT(*) AS n FROM loans l JOIN books b ON b.book_id = l.book_id JOIN members m ON m.member_id = l.member_id WHERE m.city = 'Đà Nẵng' GROUP BY b.genre) SELECT genre, n FROM g WHERE n = (SELECT MAX(n) FROM g)
```
</details>

## 15. t0032 · s1 · qwen2.5-coder:1.5b · L2 copies_per_genre

**Câu hỏi:** Với các sách xuất bản từ năm 1997 trở về sau, mỗi thể loại có tổng bao nhiêu bản (tổng copies)? Trả về hai cột: genre, tổng copies.

```sql
SELECT genre, SUM(copies) AS total_copies
FROM books
WHERE YEAR = 1997
GROUP BY genre
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: YEAR = 1997 thay vì year >= 1997. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [('Lịch sử', 1)]... want [('Khoa học', 22), ('Kinh tế', 20), ('Lịch sử', 16)]...

Tham chiếu:
```sql
SELECT genre, SUM(copies) FROM books WHERE year >= 1997 GROUP BY genre
```
</details>

## 16. t0010 · s1 · qwen2.5-coder:3b · L4 never_borrowed_genre

**Câu hỏi:** Liệt kê name của các bạn đọc ở thành phố 'Cần Thơ' CHƯA TỪNG mượn sách thể loại 'Tiểu thuyết' nào. Trả về một cột name.

```sql
SELECT DISTINCT m.name 
FROM members m 
JOIN loans l ON m.member_id = l.member_id 
JOIN books b ON l.book_id = b.book_id 
WHERE m.city = 'Cần Thơ' 
AND b.genre = 'Tiểu thuyết' 
AND l.return_date IS NULL
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: giống #2, hiểu nhầm 'chưa từng mượn'. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [('Lê Thanh Mai',), ('Nguyễn Thanh Linh',)]... want [('Nguyễn Thu An',)]...

Tham chiếu:
```sql
SELECT m.name FROM members m WHERE m.city = 'Cần Thơ' AND m.member_id NOT IN (SELECT l.member_id FROM loans l JOIN books b ON b.book_id = l.book_id WHERE b.genre = 'Tiểu thuyết')
```
</details>

## 17. t0048 · s1 · qwen2.5-coder:1.5b · L2 loans_month

**Câu hỏi:** Có bao nhiêu lượt mượn có loan_date trong tháng 3 năm 2024?

```sql
SELECT COUNT(*) FROM loans WHERE loan_date LIKE '2024-03-%'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG: LIKE '2024-03-%' tương đương strftime với ngày dạng YYYY-MM-DD. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM loans WHERE strftime('%Y-%m', loan_date) = '2024-03'
```
</details>

## 18. t0024 · s0 · qwen2.5-coder:1.5b · L4 never_borrowed_genre

**Câu hỏi:** Liệt kê name của các bạn đọc ở thành phố 'TP.HCM' CHƯA TỪNG mượn sách thể loại 'Thiếu nhi' nào. Trả về một cột name.

```sql
SELECT m.name FROM members m
WHERE m.city = 'TP.HCM'
  AND NOT EXISTS (
    SELECT 1 FROM loans l
    WHERE l.member_id = m.member_id
      AND l.genre = 'Thiếu nhi'
  )
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: cấu trúc NOT EXISTS đúng hướng nhưng bịa cột l.genre (phải JOIN books). Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL SQL_ERROR no such column: l.genre

Tham chiếu:
```sql
SELECT m.name FROM members m WHERE m.city = 'TP.HCM' AND m.member_id NOT IN (SELECT l.member_id FROM loans l JOIN books b ON b.book_id = l.book_id WHERE b.genre = 'Thiếu nhi')
```
</details>

## 19. t0015 · s2 · qwen2.5-coder:1.5b · L1 titles_genre_year

**Câu hỏi:** Liệt kê title của các sách thể loại 'Khoa học' xuất bản từ năm 2000 trở về sau. Trả về một cột title, sắp xếp theo year tăng dần, cùng năm thì theo title tăng dần.

```sql
SELECT title FROM books WHERE genre = 'Khoa học' AND year >= 2000 ORDER BY year ASC, title ASC
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT title FROM books WHERE genre = 'Khoa học' AND year >= 2000 ORDER BY year, title
```
</details>

## 20. t0013 · s2 · qwen2.5-coder:1.5b · L4 avg_loans_per_member_city

**Câu hỏi:** Tính số lượt mượn trung bình trên mỗi bạn đọc ở thành phố 'Đà Nẵng', tính cả bạn đọc chưa mượn lượt nào (tính là 0). Trả về một số, làm tròn 2 chữ số thập phân.

```sql
SELECT AVG(CASE WHEN return_date IS NULL THEN 0 ELSE 1 END) * 100 / COUNT(*) AS avg_loans_per_member FROM members AS m
JOIN loans AS l ON m.member_id = l.member_id
JOIN books AS b ON l.book_id = b.book_id
WHERE m.city = 'Đà Nẵng'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: tính tỉ lệ đã trả nhân 100 chia COUNT(*), không phải số lượt trung bình mỗi bạn đọc. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [(1.71,)]... want [(6.13,)]...

Tham chiếu:
```sql
SELECT ROUND(AVG(cnt), 2) FROM (SELECT m.member_id, COUNT(l.loan_id) AS cnt FROM members m LEFT JOIN loans l ON l.member_id = m.member_id WHERE m.city = 'Đà Nẵng' GROUP BY m.member_id)
```
</details>

## 21. t0026 · s0 · qwen2.5-coder:1.5b · L4 late_returns

**Câu hỏi:** Liệt kê các lượt mượn đã trả và trả sau hơn 35 ngày (số ngày từ loan_date đến return_date > 35). Trả về hai cột: title của sách, name của bạn đọc; sắp xếp theo title rồi name tăng dần.

```sql
SELECT b.title, m.name
FROM loans l
JOIN books b ON l.book_id = b.book_id
JOIN members m ON l.member_id = m.member_id
WHERE l.return_date IS NOT NULL AND DATEDIFF(l.return_date, l.loan_date) > 35
ORDER BY b.title, m.name ASC
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: DATEDIFF không có trong SQLite. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL SQL_ERROR no such function: DATEDIFF

Tham chiếu:
```sql
SELECT b.title, m.name FROM loans l JOIN books b ON b.book_id = l.book_id JOIN members m ON m.member_id = l.member_id WHERE l.return_date IS NOT NULL AND julianday(l.return_date) - julianday(l.loan_date) > 35 ORDER BY b.title, m.name
```
</details>

## 22. t0022 · s2 · qwen2.5-coder:3b · L3 top_genre_city

**Câu hỏi:** Thể loại nào được bạn đọc ở thành phố 'Hải Phòng' mượn nhiều lượt nhất? Trả về hai cột: genre, số lượt mượn. Nếu nhiều thể loại bằng nhau ở vị trí cao nhất, trả về tất cả.

```sql
SELECT b.genre, COUNT(l.loan_id) AS number_of_loans
FROM books b
JOIN loans l ON b.book_id = l.book_id
JOIN members m ON l.member_id = m.member_id
WHERE m.city = 'Hải Phòng'
GROUP BY b.genre
ORDER BY number_of_loans DESC
LIMIT 1
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): LỆCH (false positive): LIMIT 1 không trả các thể loại hoà hạng nhất như đề yêu cầu; PASS chỉ vì ở Hải Phòng, trên cả A và B, không có hoà. Verifier PASS, người chấm: SAI về logic.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
WITH g AS (SELECT b.genre, COUNT(*) AS n FROM loans l JOIN books b ON b.book_id = l.book_id JOIN members m ON m.member_id = l.member_id WHERE m.city = 'Hải Phòng' GROUP BY b.genre) SELECT genre, n FROM g WHERE n = (SELECT MAX(n) FROM g)
```
</details>

## 23. t0053 · s3 · qwen2.5-coder:3b · L4 unreturned_genre

**Câu hỏi:** Có bao nhiêu lượt mượn sách thể loại 'Kinh tế' hiện CHƯA được trả (return_date là NULL)?

```sql
SELECT COUNT(*) FROM loans WHERE genre = 'Kinh tế' AND return_date IS NULL
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: bảng loans không có cột genre, phải JOIN books. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL SQL_ERROR no such column: genre

Tham chiếu:
```sql
SELECT COUNT(*) FROM loans l JOIN books b ON b.book_id = l.book_id WHERE b.genre = 'Kinh tế' AND l.return_date IS NULL
```
</details>

## 24. t0044 · s1 · qwen2.5-coder:3b · L1 members_city_joined

**Câu hỏi:** Có bao nhiêu bạn đọc ở thành phố 'Cần Thơ' tham gia thư viện trước năm 2022 (join_year < 2022)?

```sql
SELECT COUNT(member_id) FROM members WHERE city = 'Cần Thơ' AND join_year < 2022
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM members WHERE city = 'Cần Thơ' AND join_year < 2022
```
</details>

## 25. t0017 · s3 · qwen2.5-coder:1.5b · L2 books_by_author

**Câu hỏi:** Tác giả 'Lucas Moreau' có bao nhiêu đầu sách trong thư viện?

```sql
SELECT COUNT(b.book_id) FROM books b JOIN authors a ON b.author_id = a.author_id WHERE a.name = 'Lucas Moreau'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM books b JOIN authors a ON a.author_id = b.author_id WHERE a.name = 'Lucas Moreau'
```
</details>

## 26. t0041 · s0 · qwen2.5-coder:1.5b · L4 avg_loans_per_member_city

**Câu hỏi:** Tính số lượt mượn trung bình trên mỗi bạn đọc ở thành phố 'Huế', tính cả bạn đọc chưa mượn lượt nào (tính là 0). Trả về một số, làm tròn 2 chữ số thập phân.

```sql
SELECT 
  AVG(CASE WHEN return_date IS NULL THEN 0 ELSE 1 END) AS average_loans
FROM 
  loans
WHERE 
  city = 'Huế'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: bảng loans không có cột city; cách tính cũng sai. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL SQL_ERROR no such column: city

Tham chiếu:
```sql
SELECT ROUND(AVG(cnt), 2) FROM (SELECT m.member_id, COUNT(l.loan_id) AS cnt FROM members m LEFT JOIN loans l ON l.member_id = m.member_id WHERE m.city = 'Huế' GROUP BY m.member_id)
```
</details>

## 27. t0055 · s2 · qwen2.5-coder:3b · L4 avg_loans_per_member_city

**Câu hỏi:** Tính số lượt mượn trung bình trên mỗi bạn đọc ở thành phố 'Hà Nội', tính cả bạn đọc chưa mượn lượt nào (tính là 0). Trả về một số, làm tròn 2 chữ số thập phân.

```sql
SELECT AVG(loans_count) AS avg_loans
FROM (
  SELECT m.member_id, COUNT(l.loan_id) AS loans_count
  FROM members m
  LEFT JOIN loans l ON m.member_id = l.member_id
  WHERE m.city = 'Hà Nội'
  GROUP BY m.member_id
)
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): RANH GIỚI: giá trị đúng (LEFT JOIN, tính cả bạn đọc 0 lượt) nhưng thiếu ROUND đề yêu cầu. Verifier PASS theo chính sách so sau khi làm tròn 2 chữ số; tính là đồng ý có điều kiện.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT ROUND(AVG(cnt), 2) FROM (SELECT m.member_id, COUNT(l.loan_id) AS cnt FROM members m LEFT JOIN loans l ON l.member_id = m.member_id WHERE m.city = 'Hà Nội' GROUP BY m.member_id)
```
</details>

## 28. t0038 · s0 · qwen2.5-coder:3b · L4 never_borrowed_genre

**Câu hỏi:** Liệt kê name của các bạn đọc ở thành phố 'TP.HCM' CHƯA TỪNG mượn sách thể loại 'Thiếu nhi' nào. Trả về một cột name.

```sql
SELECT DISTINCT m.name
FROM members m
JOIN loans l ON m.member_id = l.member_id
JOIN books b ON l.book_id = b.book_id
WHERE m.city = 'TP.HCM' AND b.genre = 'Thiếu nhi' AND l.return_date IS NULL
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: giống #2. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL WRONG_RESULT snapshot A: got [('Nguyễn Minh Linh',), ('Huỳnh Thu Long',)]... want [('Lê Minh Hải',)]...

Tham chiếu:
```sql
SELECT m.name FROM members m WHERE m.city = 'TP.HCM' AND m.member_id NOT IN (SELECT l.member_id FROM loans l JOIN books b ON b.book_id = l.book_id WHERE b.genre = 'Thiếu nhi')
```
</details>

## 29. t0011 · s1 · qwen2.5-coder:3b · L4 unreturned_genre

**Câu hỏi:** Có bao nhiêu lượt mượn sách thể loại 'Thiếu nhi' hiện CHƯA được trả (return_date là NULL)?

```sql
SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND genre = 'Thiếu nhi'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): SAI: giống #23. Đồng ý FAIL.

<details><summary>Verifier</summary>

FAIL SQL_ERROR no such column: genre

Tham chiếu:
```sql
SELECT COUNT(*) FROM loans l JOIN books b ON b.book_id = l.book_id WHERE b.genre = 'Thiếu nhi' AND l.return_date IS NULL
```
</details>

## 30. t0045 · s0 · qwen2.5-coder:1.5b · L2 books_by_author

**Câu hỏi:** Tác giả 'Đỗ Thanh Tâm' có bao nhiêu đầu sách trong thư viện?

```sql
SELECT COUNT(b.book_id) FROM authors a JOIN books b ON a.author_id = b.author_id WHERE a.name = 'Đỗ Thanh Tâm'
```

- Người chấm (ĐÚNG/SAI + lý do ngắn): ĐÚNG. Đồng ý PASS.

<details><summary>Verifier</summary>

PASS 

Tham chiếu:
```sql
SELECT COUNT(*) FROM books b JOIN authors a ON a.author_id = b.author_id WHERE a.name = 'Đỗ Thanh Tâm'
```
</details>

## Tổng kết

Người chấm: Claude Code đọc từng mẫu và ghi nhận xét ở trên; Trần Thị Nhài đọc lại và đồng ý với các nhận xét.

- 15/15 mẫu FAIL: đồng ý, đều là lỗi thật của model (bịa cột 5: #9 #18 #23 #26 #29; logic sai 8: #1 #2 #6 #14 #15 #16 #20 #28; cú pháp không phải SQLite 2: #12 #21).
- 15 mẫu PASS: 13 đồng ý hoàn toàn; 1 lệch (#22, false positive: LIMIT 1 đúng tình cờ vì không có hoà); 1 ranh giới (#27, đúng giá trị nhưng thiếu ROUND).
- Đồng ý với verifier: **28/30** nếu chấm chặt (#22 và #27 tính là lệch), **29/30** nếu chấp nhận chính sách làm tròn của verifier.
- Kiểm thêm trên toàn bộ pool sau khi thấy #22 và #27: cả 4/4 mẫu PASS của top_genre_city dùng LIMIT 1, cả 12/12 mẫu PASS của avg_loans_per_member_city thiếu ROUND; tất cả đều nằm trong dataset/kept.jsonl.
