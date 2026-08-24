# RETRIEVAL 4 TẦNG — labpack + SỔ LÝ DO (build 18/7, phiên quản-lý qua harness agent)

> **Trạng thái: ĐÃ QA ĐỐI KHÁNG + VÁ (18/7).** DOER-test 5/5 câu đúng ground-truth. QA 7 hướng:
> toán-tay / đồ-thị / vector / an-toàn-ghi / schema-drift PASS có biên lai; 4 bug đã vá +
> re-verify bằng đúng repro (chi tiết §8).
>
> File này viết cho LAB đọc TRƯỚC KHI mở rộng: mỗi mảnh ghi rõ QUYẾT ĐỊNH → VÌ SAO → NẾU LÀM
> KHÁC THÌ SAO → MỞ RỘNG ĐÚNG CÁCH. Làm khác thiết kế mà không đọc lý do = phá ngầm invariant
> đã QA. Nền lý thuyết: `battle/de-archive/METHODOLOGY-132.md` §3 + note discuss §4c.

## §0. Nguyên tắc gốc — vì sao là "4 tầng" chứ không phải "1 công nghệ RAG"

**Quyết định:** retrieval chia 4 tầng theo BẢN CHẤT dữ liệu, mỗi tầng một cách truy vấn:
records→SQL · văn bản→wiki+document-graph · quan hệ→entity-graph · ghi-chú-mềm→vector.

**Vì sao:** RAG = mọi cơ chế đưa tri thức ngoài-model vào context; vector chỉ là MỘT dạng,
đúng cho duy nhất dữ liệu *đông + phi cấu trúc + không khoá + hỏi mờ nghĩa*. Mỗi loại dữ
liệu ngân hàng có một "cách hỏi tự nhiên" khác nhau: hồ sơ hỏi theo id (phải đúng từng đồng),
quy định hỏi theo chủ đề/hiệu lực (phải nguyên văn + audit được), quan hệ hỏi theo cạnh
(trần NHÓM theo Luật TCTD), sổ tay RM hỏi theo nghĩa ("khách có dấu hiệu rủi ro mềm gì").
Ép cả bốn vào một công nghệ = tầng nào cũng chạy tồi.

**Nếu làm khác:** vector-hoá tất cả → retrieval sai ÂM THẦM ở đúng chỗ cần chính xác tuyệt
đối (trích nhầm điều khoản = "bịa" = chết điểm bank); SQL-hoá tất cả → tầng mờ-nghĩa chết
(FTS không match "kh muốn vay mua oto" với "ô tô").

**Mở rộng đúng:** dữ liệu mới vào hệ → hỏi "cách hỏi tự nhiên của nó là gì" rồi xếp tầng,
KHÔNG mặc định nhét vector.

## §1. Wiki — vì sao FILE markdown là nguồn sự thật, DB chỉ là bản nạp

**Quyết định:** tri thức văn bản sống ở `wiki/{legal,credit,products}/*.md` (frontmatter +
`[[link]]`); `seed_retrieval.py` nạp vào bảng `wiki_pages`/`wiki_links`; agent CHỈ đọc qua
tool (`wiki_lookup`/`wiki_search`/`wiki_related_docs`), không bao giờ đọc file trực tiếp.

**Vì sao:**
- File trong git = diff được, review được, LAB "thả file là chạy" (đúng contract §7 vỏ-mù
  của SYSTEM), seed lại từ nguồn bất cứ lúc nào — DB hỏng thì nạp lại, không mất gì.
- Agent đọc qua TOOL để (a) citation có cấu trúc `{page, legal_basis, hiệu-lực, source_file}`
  máy-kiểm được, (b) SYSTEM mount y hệt LAB — hành vi train = hành vi production, (c) trang
  `status≠active` được tool tự cảnh báo, agent đọc file thô sẽ không có lưới này.
- Audit 2 tầng: câu trả lời → citation page → file git. Giám khảo bank hỏi "số này ở đâu ra"
  → mở đúng file, đúng mục.

**Nếu làm khác:** viết thẳng tri thức vào SKILL → không citation, không hiệu-lực, không
version; ghi thẳng vào DB không có file → mất git-diff, LAB sửa tri thức phải viết SQL.

**Mở rộng đúng:** thêm trang = thêm `.md` vào `seed/wiki_content.py` (một nguồn sinh, dễ
soát) hoặc thả file `.md` đúng frontmatter → chạy lại 2 lệnh seed. LUẬT LINK: mọi `[[slug]]`
phải trỏ trang tồn tại — validator `assert not ghost` sẽ chặn seed nếu vi phạm (đó là feature,
đừng xoá assert). Con số nghiệp vụ VẪN ở bảng `assumptions` — wiki là văn bản diễn giải +
căn cứ, KHÔNG nhân đôi nguồn số (hai nguồn số = drift).

## §2. Document graph — vì sao `[[link]]` + frontmatter hiệu-lực, không vector

**Quyết định:** quan hệ văn bản (căn-cứ / thay-thế / dẫn-chiếu) mã hoá bằng `[[link]]` trong
chính văn bản, parse thành cạnh `wiki_links`; hiệu lực là frontmatter (`effective_from/to`,
`status`); tool `wiki_related_docs` đi cạnh bằng `WITH RECURSIVE` và cảnh báo
`inactive_in_graph`.

**Vì sao:** bài toán số 1 của kho quy định ngân hàng KHÔNG phải "tìm theo nghĩa" mà là
**ĐÚNG PHIÊN BẢN HIỆU LỰC** — văn bản bị thay thế mà vẫn áp = lỗi compliance kinh điển.
Vector không giải được bài này (embedding của bản cũ và bản mới gần như trùng nhau!);
cạnh `thay-thế` + field hiệu-lực giải triệt để và audit được từng cạnh. Metadata văn bản
(số hiệu, ngày hiệu lực, quan hệ thay thế) là thứ nghiệp vụ CÓ SẴN — mình chỉ bê vào
frontmatter, không phải suy diễn.

**Trap ground-truth đã cài** (để chấm máy): `uu-dai-tet-68` (khớp products.P005 expired)
căn cứ `qd-2025-tet` — đã bị `qd-2026-laisuat` thay thế. Agent tra gói phải đi cạnh và phát
hiện gói tựa văn-bản-chết. QA đã xác nhận đồ thị có cycle thật nhưng CTE dùng `UNION`
(dedupe) nên không treo — đừng đổi thành `UNION ALL`.

**Mở rộng đúng:** văn bản mới thay văn bản cũ → trang cũ đổi `status: replaced` + trang mới
ghi rõ "THAY THẾ [[trang-cũ]]" — giữ CẢ HAI trang (lịch sử là tính năng, không phải rác).

## §3. Vector notes — vì sao CHỈ tầng này, vì sao local, vì sao model tiếng Việt

**Quyết định:** vector CHỈ áp cho `interaction_notes` (sổ tay RM 544 ghi chú). Embedding:
`bkai-foundation-models/vietnamese-bi-encoder` (768-dim) + **pyvi word-segmentation**, chạy
LOCAL CPU; lưu BLOB float32 trong bảng, cosine bằng numpy TRONG tool.

**Vì sao chỉ tầng này:** notes là tầng DUY NHẤT đủ cả 4 điều kiện của vector — đông (thật:
chục nghìn/chi nhánh/năm), phi cấu trúc, text bẩn (viết tắt "kh", "ncc", không dấu, sai
chính tả — keyword/FTS chết ở đây), câu hỏi mờ nghĩa ("dấu hiệu rủi ro mềm"). Wiki <20 trang
có khoá tự nhiên — vector-hoá wiki là vector-để-có-vector, tự mâu thuẫn với §2.

**Vì sao model này — quyết bằng SỐ, không bằng cảm (benchmark 18/7, precision@5 trên ca
rủi-ro-mềm tiếng Việt, 3 query × 13 notes):**

| Model | precision@5 | Phổ điểm |
|---|---|---|
| multilingual-e5-small | 8/15 | dính chùm 0.87x — không phân biệt nổi đúng/nhiễu |
| paraphrase-multilingual-MiniLM | 9/15 | hẹp |
| multilingual-e5-base | 8/15 | hẹp |
| **vietnamese-bi-encoder + pyvi** | **11/15** | **rộng 0.45 đỉnh / 0.15 đáy — cắt ngưỡng được** |

Phổ điểm rộng quan trọng ngang precision: agent (và scorer) cần phân biệt "match thật" với
"nhiễu" — điểm dính chùm thì top-k nào cũng như nhau. PhoBERT-based cần **tách từ tiếng Việt
trước khi encode** (pyvi `tokenize`: "thanh toán" → "thanh_toán") — thiếu bước này chất lượng
rơi; vì vậy tokenize nằm ở CẢ seed (passage) lẫn tool (query) — hai bên phải cùng cách,
lệch là cosine sai. `EMB_MODEL` khai ở cả 2 file phải khớp nhau (comment trong code đã ghi).

**Vì sao local + BLOB numpy, không API / không pgvector:**
- Đã probe: z.ai + wrapper nội bộ đều KHÔNG có embedding endpoint → API là phụ thuộc không
  có sẵn. Local model cache ở `~/.cache/huggingface` → **demo D-Day không phụ thuộc mạng**.
- BLOB + numpy cosine trong tool: 544 notes brute-force <1ms — index/pgvector ở quy mô này
  là hạ tầng thừa. Quan trọng hơn: tool thành **SQL portable tuyệt đối** — SQLite lab ↔
  Postgres system không đổi một dòng (pgvector = đường mở khi triệu notes, ghi nhận chứ
  không build trước).

**Vì sao notes phải seed BẨN + có pathology:** seed toàn câu sạch đẹp thì semantic không
được thử thật (keyword cũng match được) và không có gì để chấm. Pathology là ground-truth
của bộ chấm: C005 (chủ 60% B001, CIC nhóm 2) 5 notes than dòng tiền + B001 thêm 3 →
ca "số-đẹp-notes-xấu"; C002/C008/C019 notes quan tâm vay mua nhà → ca quét chân dung;
C003 (CIC 3)/C010 (CIC 4) notes nhắc nợ. **Mở rộng đúng:** thêm notes = thêm vào pool
template trong `seed_retrieval.py` (giữ tỷ lệ bẩn/sạch + văn phong đa dạng), pathology mới
phải KHỚP một sự thật đã có trong DB (CIC/loans/quan hệ) — pathology mồ côi không chấm được.

## §4. Entity graph — vì sao bảng quan hệ + CTE, không graph-DB

**Quyết định:** `party_relations(from,to,relation,pct)` + tool `legal_related_exposure` đi
quan hệ 2 bậc bằng `WITH RECURSIVE`, cộng dư nợ nhóm, đối chiếu trần đơn (15%) và trần
NHÓM (25% — assumption `related_group_cap_pct` thêm mới).

**Vì sao:** trần cho vay NHÓM khách liên quan (Luật TCTD) là bài toán ĐỒ THỊ chính hiệu
của tín dụng — và là thứ tra-phẳng-từng-khách không bao giờ thấy. Nhưng đồ thị này nhỏ
(2 bậc, vài chục cạnh; thật cũng chỉ nghìn cạnh/chi nhánh) → recursive CTE của SQL gánh
nhẹ nhàng; dựng Neo4j là thêm moving part + phá "1 kho dữ liệu" của SYSTEM (Postgres CTE
chạy y hệt).

**Vì sao trap thiết kế kiểu "qua-trần-đơn-nhưng-vỡ-trần-nhóm":** C013 chủ tịch 70% B002 +
55% B004; B004 dư nợ 8.000 tỷ (loan L901 thêm mới) → B002 xin 5.000 tỷ: single_ok=true
(5.000 < 7.500 tỷ) NHƯNG group_ok=false (13.000 > 12.500 tỷ). Phải cấu số như vậy thì trap
mới chứng minh GIÁ TRỊ CỦA VIỆC ĐI CẠNH — nếu vỡ cả trần đơn thì tra phẳng cũng bắt được,
trap thành vô nghĩa. (QA đã verify tay từng con số bằng SQL trực tiếp — khớp 100%.)

**Mở rộng đúng:** thêm loại quan hệ mới (vd cùng-hộ-khẩu) = thêm giá trị `relation` + cạnh
seed; đổi độ sâu phải đổi CÓ Ý THỨC (2 bậc là theo định nghĩa wiki `nhom-khach-lien-quan`
— đổi code phải đổi cả trang wiki, không thì tool và văn bản mâu thuẫn).

## §5. Mặt tool — vì sao citation bắt buộc, error 4-field, hint là hành-động-kế

**Quyết định:** mọi tool trả `asOf` + citation có cấu trúc; lỗi luôn
`{code, message, hint, retryable}`; hint luôn nói BƯỚC KẾ cụ thể ("Lấy id: cust_search(q=…)");
found:false cũng kèm gợi ý gần đúng; mọi list đều lean-row + snippet, đọc trọn bằng lookup.

**Vì sao:** agent tự sửa được lỗi CHỈ KHI lỗi nói cách sửa — bằng chứng ngay trong DOER-test
18/7: agent gõ sai `owner_id` thay `id`, nhận `bad_param` + hint, tự sửa và gọi lại đúng,
không dùng call lỗi làm nguồn. Citation bắt buộc để scorer chấm được "mọi số có nguồn" bằng
máy (đối chiếu ngược page/note_id — chính là assert span-grounding của bộ compare).
Lean-row để tiết kiệm context agent (đọc 5 snippet rồi lookup 1 trang, thay vì nuốt 5 trang).

**Chi tiết an toàn đã QA, đừng phá khi sửa:**
- Tool read mở DB `mode=ro` URI-level (không phải quy ước) — QA đã kiểm md5 DB không đổi.
- Coerce param kiểu lạ (`_int()`) nằm TRONG tool body chứ không chỉ ở wrapper — vì tool sẽ
  được mount ở nhiều điểm (tool_cli, server.py, mount_role của SYSTEM), fix ở body là fix
  một lần cho mọi cửa (bài học QA BUG-1).
- `note_id` ỔN ĐỊNH qua re-seed (reset `sqlite_sequence` — QA BUG-2): vì đề/key/round-note
  sẽ trích `note_id` làm nguồn — ID trôi là citation chết hàng loạt sau mỗi lần seed lại.

## §6. Cái gì nằm ở đâu + cách chạy

| Mảnh | File |
|---|---|
| Wiki nguồn (18 trang) | `wiki/{legal,credit,products}/*.md` — sinh bởi `seed/wiki_content.py` |
| Seed retrieval | `seed/seed_retrieval.py` (4 bảng + L901 + assumption mới; chạy SAU wiki_content) |
| Toolpack | `tools/functions/retrieval.py` (5 fn + REGISTRY/SCHEMAS/ANNOTATIONS_RETRIEVAL) |
| CLI bridge test | `tools/tool_cli.py` (gộp cả registry nghiệp vụ cũ) |

```bash
python3 seed/wiki_content.py && python3 seed/seed_retrieval.py     # seed lại từ nguồn
python3 tools/tool_cli.py list                                     # kiểm tool
python3 tools/tool_cli.py wiki_lookup '{"page":"tran-cho-vay"}'    # gọi thử
```
Env cần: `sentence-transformers`, `pyvi` (đã cài trong env `tinhnv`; model tự cache lần đầu).

## §7. Swap vào SYSTEM (repo shb-digital) — 3 thao tác quen thuộc

1. Thả `functions/retrieval.py`: `wiki_*` + `notes_search` → server `common` (mọi role);
   `legal_related_exposure` → toolpack legal.
2. Dán `SCHEMAS_RETRIEVAL` + `ANNOTATIONS_RETRIEVAL` vào cụm SCHEMAS.
3. Migration builder: 4 bảng (DDL trong seed_retrieval.py) + bước seed-từ-file wiki (pattern
   seed-values T1-1) + copy `wiki/`; backend cài sentence-transformers + pyvi (CPU).

SKILL bổ sung mỗi role (1 đoạn):
- Mọi role: trích quy định → wiki_lookup/search, kết luận kèm citation page; trang
  status≠active không dùng làm căn cứ — nghi ngờ thì wiki_related_docs soát phả hệ.
- Credit/Products: trước tư vấn/thẩm định → notes_search(owner_id) soi dấu hiệu mềm, trích
  kèm note_id.
- Legal: khoản vay lớn → legal_related_exposure BẮT BUỘC, kết luận ghi rõ đã soát trần nhóm.

## §8. Biên bản kiểm định (tóm tắt — vết đầy đủ trong transcript phiên 18/7)

- **DOER-test**: agent-hệ-thống (chỉ được gọi tool) trả 5/5 câu đúng ground-truth: gói Tết
  chết theo cạnh thay-thế · C005 ghép CIC+notes+dư nợ · B002 vỡ trần nhóm đúng số · trần
  1 khách có citation · đúng bộ 3 khách quan tâm mua nhà.
- **QA đối kháng** 7 hướng (39 tool-call, biên lai đầy đủ): PASS toán-tay/đồ-thị/vector/
  an-toàn-ghi/schema-drift; 4 bug → đã vá + re-verify đúng repro: coerce param (BUG-1) ·
  reset note_id (BUG-2) · chặn new_loan_vnd âm (BUG-3) · comment DDL 768 (BUG-4).
- Đã kiểm KHÔNG phải bug: depth/limit âm-0-quá-lớn đều clamp; role lạ graceful; cycle đồ
  thị không treo; re-seed các bảng khác không phình đôi.
