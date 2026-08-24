"""seed_retrieval.py — seed 4 tầng retrieval vào shb-132.db (CHỈ THÊM, không sửa bảng cũ).

Tạo: wiki_pages + wiki_links (document graph, parse [[slug]] từ wiki/*.md)
     interaction_notes (+embedding BLOB float32 — sổ tay RM, tầng vector)
     party_relations (entity graph — nhóm khách liên quan)
     + 1 assumption mới: related_group_cap_pct=0.25

Ground-truth pathology (để chấm máy được):
- C005 Hoàng Minh Đức (CIC nhóm 2, chủ 60% B001 Xưởng X): chuỗi notes than dòng tiền
  → rủi ro mềm mà DSCR không thấy.
- C013 Đỗ Đức Lòng: chủ tịch 70% B002 + 55% B004; B004 dư nợ 8.000 tỷ (loan mới L901)
  → B002 xin ~5.000 tỷ: qua trần đơn (7.500 tỷ) nhưng VỠ trần nhóm 12.500 tỷ.
- C002, C008, C019 quan tâm vay mua nhà (query semantic "ai quan tâm vay mua nhà").
- C003 (CIC 3), C010 (CIC 4): notes nhắc nợ/khất nợ.

Chạy: python3 seed/wiki_content.py && python3 seed/seed_retrieval.py   (từ mission root)
"""
from __future__ import annotations

import pathlib
import random
import re
import sqlite3
import sys

# numpy CHỈ dùng trong embed_notes() (tobytes của vector) — import LAZY ở đó, không ở top-level:
# QA 18/7 phát hiện env "trơn" (không cả numpy, chưa nói sentence-transformers/pyvi) thì top-level
# import numpy sẽ crash TRƯỚC KHI main() chạy, kéo chết luôn wiki/relations dù embed_notes() đã
# tự bọc try/except ImportError riêng — sửa tại nguồn để "KHÔNG để wiki chết theo" là thật.

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB = ROOT / "seed" / "shb-132.db"
WIKI = ROOT / "wiki"
# benchmark 18/7 trên ca rủi-ro-mềm tiếng Việt: e5-small 8/15, MiniLM 9/15,
# vietnamese-bi-encoder (PhoBERT, +pyvi segment) 11/15 + phổ điểm phân biệt rõ → CHỐT
EMB_MODEL = "bkai-foundation-models/vietnamese-bi-encoder"   # 768-dim, local CPU

rng = random.Random(132)

WIKILINK = re.compile(r"\[\[([a-z0-9\-]+)\]\]")


# ───────────────────────────── schema ─────────────────────────────

DDL = """
CREATE TABLE IF NOT EXISTS wiki_pages(
  id TEXT PRIMARY KEY,            -- slug
  role TEXT NOT NULL,
  title TEXT NOT NULL,
  topic TEXT,
  tags TEXT,
  legal_basis TEXT,
  effective_from TEXT,
  effective_to TEXT,
  status TEXT DEFAULT 'active',   -- active | expired | replaced | amended
  body TEXT NOT NULL,
  source_file TEXT,
  so_hieu TEXT,                   -- số hiệu văn bản QPPL thật (vd '39/2016/TT-NHNN') — null cho trang cũ
  dieu TEXT,                      -- 'Điều X' / 'Điều X khoản Y' — null cho trang cũ
  amended_by TEXT,                -- số hiệu văn bản sửa đổi điều này, nếu có
  source_url TEXT,                -- URL nguồn cào (thuvienphapluat/vanban.chinhphu.vn/luatvietnam)
  crawled_at TEXT,                -- ngày cào (QA đối chiếu 2 nguồn)
  cite_as TEXT                    -- chuỗi trích dẫn CHUẨN tra-ngược-được (eval 23/8 FIX 3 — agent
                                   -- CHÉP nguyên văn, không tự ghép 2 trang thành 1 số hiệu bịa)
);
CREATE TABLE IF NOT EXISTS wiki_links(
  from_page TEXT NOT NULL,
  to_page TEXT NOT NULL,
  PRIMARY KEY(from_page, to_page)
);
CREATE TABLE IF NOT EXISTS interaction_notes(
  note_id INTEGER PRIMARY KEY AUTOINCREMENT,
  owner_id TEXT NOT NULL,
  ts TEXT NOT NULL,
  channel TEXT NOT NULL,          -- meet | call | email | branch
  rm TEXT NOT NULL,
  note_text TEXT NOT NULL,
  embedding BLOB                  -- float32[768], vietnamese-bi-encoder (+pyvi segment)
);
CREATE TABLE IF NOT EXISTS party_relations(
  from_id TEXT NOT NULL,          -- cá nhân/pháp nhân
  to_id TEXT NOT NULL,
  relation TEXT NOT NULL,         -- owns | chairman | guarantor | spouse
  pct REAL,                       -- % sở hữu nếu owns
  PRIMARY KEY(from_id, to_id, relation)
);
"""


# ───────────────────────────── wiki ─────────────────────────────

def parse_page(path: pathlib.Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    front = dict(re.findall(r"^([a-z_]+):\s*(.+)$", m.group(1), re.M))
    return {**front, "body": m.group(2).strip(), "source_file": str(path.relative_to(ROOT))}


def _ensure_wiki_columns(db: sqlite3.Connection) -> None:
    """Migration ít-xâm-lấn: DB cũ (seed trước 18/7) có wiki_pages 11 cột, không có so_hieu/
    dieu/amended_by/source_url/crawled_at (anchor citation — NHIỆM VỤ 3). ALTER thêm cột nếu
    thiếu, KHÔNG đụng dữ liệu/cột cũ. Idempotent — chạy lại nhiều lần vẫn an toàn."""
    have = {r[1] for r in db.execute("PRAGMA table_info(wiki_pages)")}
    for col in ("so_hieu", "dieu", "amended_by", "source_url", "crawled_at", "cite_as"):
        if col not in have:
            db.execute(f"ALTER TABLE wiki_pages ADD COLUMN {col} TEXT")


def seed_wiki(db: sqlite3.Connection) -> None:
    _ensure_wiki_columns(db)
    db.execute("DELETE FROM wiki_pages"); db.execute("DELETE FROM wiki_links")
    pages = [parse_page(p) for p in sorted(WIKI.glob("*/*.md"))]
    for p in pages:
        db.execute("""INSERT INTO wiki_pages
                     (id, role, title, topic, tags, legal_basis, effective_from, effective_to,
                      status, body, source_file, so_hieu, dieu, amended_by, source_url, crawled_at,
                      cite_as)
                     VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (p["id"], p["role"], p["title"], p.get("topic"), p.get("tags"),
                    p.get("legal_basis"), p.get("effective_from"), p.get("effective_to"),
                    p.get("status", "active"), p["body"], p["source_file"],
                    p.get("so_hieu"), p.get("dieu"), p.get("amended_by"),
                    p.get("source_url"), p.get("crawled_at"), p.get("cite_as")))
        for target in set(WIKILINK.findall(p["body"] + " " + p.get("legal_basis", ""))):
            db.execute("INSERT OR IGNORE INTO wiki_links VALUES (?,?)", (p["id"], target))
    n = db.execute("SELECT COUNT(*) FROM wiki_pages").fetchone()[0]
    e = db.execute("SELECT COUNT(*) FROM wiki_links").fetchone()[0]
    # cạnh phải trỏ tới trang tồn tại (link kỷ luật)
    ghost = db.execute("""SELECT from_page, to_page FROM wiki_links
                          WHERE to_page NOT IN (SELECT id FROM wiki_pages)""").fetchall()
    assert not ghost, f"ghost links: {ghost}"
    print(f"wiki: {n} pages, {e} edges, 0 ghost")


# ───────────────────────────── notes ─────────────────────────────

CHANNELS = ["meet", "call", "email", "branch"]
RMS = ["rm_thanh", "rm_hoa", "rm_long", "rm_vy"]

# pool template đa văn phong: chuẩn / viết tắt / lỗi chính tả nhẹ — {ten} = tên gọi
# NHIỆM VỤ 4 (18/7, phình notes): pool mở rộng ~3x/nhóm để 544→~2000-2500 KHÔNG lặp y hệt
# cùng 1 câu quá nhiều lần cho 1 khách (README §3: "giữ tỷ lệ bẩn/sạch + văn phong đa dạng").
GENERIC = [
    "Khách hỏi lãi suất vay tiêu dùng, đã gửi biểu lãi hiện hành.",
    "kh hỏi ls gói tiêu dùng, hẹn gửi bảng ls qua zalo",
    "Tư vấn mở thẻ tín dụng, khách cân nhắc thêm.",
    "Khách muốn tăng hạn mức thẻ, hướng dẫn bổ sung sao kê lương.",
    "kh hoi thu tuc tat toan truoc han, da giai thich phi 1%",
    "Nhắc lịch trả nợ kỳ này, khách xác nhận sẽ chuyển đúng hạn.",
    "Khách gửi tiết kiệm 200tr kỳ hạn 6 tháng.",
    "kh phàn nàn app hay lỗi otp, đã hướng dẫn cập nhật",
    "Giới thiệu bảo hiểm nhân thọ liên kết, khách chưa quan tâm.",
    "Khách hỏi tỷ giá USD, tư vấn chuyển tiền du học cho con.",
    "hen gap kh tuan sau ban ke hoach tai chinh nam",
    "Khách cập nhật CCCD mới tại quầy, hồ sơ đã đồng bộ.",
    "kh hỏi vay mua oto trả góp, gửi đk gói tiêu dùng",
    "Khách than phí chuyển khoản liên NH, đã tư vấn gói miễn phí.",
    "Sinh nhật khách, gửi quà tri ân phân khúc thân thiết.",
    "Khách hỏi cách đăng ký internet banking, hướng dẫn qua điện thoại.",
    "kh muon rut tiet kiem truoc han, giai thich mat lai, kh can nhac them",
    "Tư vấn combo tài khoản số đẹp, khách hẹn suy nghĩ.",
    "Khách báo mất thẻ ATM, đã hướng dẫn khóa thẻ qua app + làm lại thẻ mới.",
    "kh hoi ve goi tiet kiem tich luy cho con, gui bang lai so sanh",
    "Khách thắc mắc phí thường niên thẻ tín dụng, đã giải thích miễn phí năm đầu.",
    "Gặp khách tại nhà theo lịch hẹn, tư vấn combo bảo hiểm sức khỏe.",
    "kh chuyen tien nham tk, huong dan lam don tra soat",
    "Khách hỏi thủ tục ủy quyền giao dịch cho người thân.",
    "Nhắc khách xác thực sinh trắc học theo quy định mới, khách đồng ý ra quầy.",
    "kh hoi lai suat tiet kiem online cao hon quay giao dich khong",
    "Khách phàn nàn chờ lâu tại quầy giờ cao điểm, đã xin lỗi + ghi nhận.",
    "Tư vấn khách doanh nghiệp nhỏ mở tài khoản thanh toán lương nhân viên.",
    "kh hoi co ho tro lai suat cho sv vay hoc phi khong",
    "Khách xác nhận đã nhận OTP, hoàn tất giao dịch chuyển khoản lớn.",
    "Gọi chăm sóc định kỳ, khách hài lòng dịch vụ hiện tại.",
    "kh can sao ke 6 thang de vay ngan hang khac, da xuat qua app",
    "Khách hỏi cách liên kết ví điện tử với tài khoản ngân hàng.",
    "Tư vấn khách chuyển đổi sang gói tài khoản miễn phí toàn bộ.",
    "kh hoi thu tuc dong bao hiem khoan vay, huong dan lien he cong ty bh",
    "Khách hẹn ra quầy bổ sung giấy tờ cho hồ sơ mở thẻ tín dụng.",
    "Nhắc khách kỳ sao kê thẻ tín dụng sắp đến hạn thanh toán.",
    "kh khen nhan vien tu van nhiet tinh dot mo tk truoc",
    "Khách hỏi về chương trình tích điểm đổi quà cuối năm.",
]
HOUSE_INTENT = [   # C002 C008 C019 — ground-truth "quan tâm vay mua nhà"
    "Khách hỏi thủ tục vay mua nhà, quan tâm gói thế chấp kỳ hạn dài.",
    "kh dang xem can ho 2.1 ty o q7, hoi vay dc bn %, noi so bo ltv 70%",
    "Khách nhờ ước tính trả góp nếu vay 1.5 tỷ mua nhà 15 năm.",
    "vc khách tính mua nhà cuối năm, muốn chuẩn bị hồ sơ vay thế chấp sớm",
    "Khách hỏi giấy tờ cần chuẩn bị để vay mua căn hộ chung cư.",
    "kh dinh mua dat xay nha, hoi co vay dc khong hay chi vay nha co san",
    "Khách so sánh lãi suất thế chấp giữa SHB và ngân hàng khác đang xem.",
    "hoi mua nha tra gop 20 nam, luong 2 vc gop lai duoc khong",
    "Khách hẹn RM đi thẩm định sơ bộ căn nhà đang muốn mua.",
    "kh can tu van ho so vay mua nha lan dau, chua biet bat dau tu dau",
    "Khách hỏi có được vay thế chấp bằng chính căn nhà sắp mua không.",
    "dang coc mua nha 1.8ty, can giai ngan gap trong thang sau",
]
CASHFLOW_RISK = [  # C005 (+C003/C010 phần nhắc nợ) — "rủi ro mềm dòng tiền"
    "Khách than dòng tiền xưởng dạo này yếu, đơn hàng giảm mạnh.",
    "kh noi cham thanh toan ncc 2 thang nay, dang xoay von",
    "Khách nhắc chuyện xin giãn kỳ trả nợ tháng tới vì thu hồi công nợ chậm.",
    "Gặp tại xưởng: hàng tồn nhiều, khách lo quý sau còn khó hơn.",
    "kh hỏi nếu chậm trả 1 kỳ thì bị gì, đã cảnh báo nhảy nhóm nợ",
    "Khách than đơn hàng xuất khẩu bị hoãn, dòng tiền về chậm hơn dự kiến.",
    "kh noi phai vay nong ben ngoai bu tien luong cong nhan thang nay",
    "Khách xin tư vấn phương án cơ cấu lại nợ do doanh thu sụt giảm.",
    "Ghé xưởng thăm: máy móc mới mua chưa sinh lời, áp lực trả nợ tăng.",
    "kh hoi ky nay tra tre vai ngay co bi nhay nhom cic khong",
    "Khách than khách hàng lớn nhất chậm thanh toán công nợ 2 tháng.",
    "Gọi điện: khách xin khất kỳ trả nợ tháng này, hẹn trả bù tháng sau.",
    "kh noi dang can doi lai dong tien, xin giam tam thoi so tien tra hang thang",
    "Khách chia sẻ lo lắng chi phí nguyên liệu tăng ăn vào lợi nhuận.",
    "kh hoi thu tuc gia han no neu kho khan keo dai",
]
COLLECTION = [     # C003 (CIC3), C010 (CIC4)
    "Gọi nhắc nợ quá hạn, khách hứa thanh toán trong tuần.",
    "kh khat no ky nay, hen dau thang toi, da lap bien ban",
    "Khách trình bày khó khăn, đề nghị gặp trao đổi phương án trả nợ.",
    "Không liên lạc được, để lại tin nhắn yêu cầu liên hệ chi nhánh.",
    "Khách xin gặp trực tiếp để bàn phương án trả nợ dần theo tháng.",
    "kh noi dang that nghiep, xin khat 1 thang moi co tien tra",
    "Gọi nhắc nợ lần 2, khách cam kết chuyển 1 phần trong tuần này.",
    "Đã gửi thông báo nhắc nợ qua email + sms, chưa thấy phản hồi.",
    "kh hen ra chi nhanh tuan sau ky bien ban cam ket tra no",
    "Khách người nhà nghe máy thay, báo khách đang đi công tác xa.",
    "Nhắc nợ qua zalo, khách đã xem tin nhắn nhưng chưa phản hồi.",
    "kh xin giam lai phat qua han vi kho khan dot xuat",
]

CUSTOMERS = [f"C{i:03d}" for i in range(1, 31)]


def gen_notes(db: sqlite3.Connection) -> list[tuple]:
    db.execute("DELETE FROM interaction_notes")
    # QA 18/7 BUG-2: reset autoincrement để note_id ỔN ĐỊNH qua re-seed (citation không chết)
    db.execute("DELETE FROM sqlite_sequence WHERE name='interaction_notes'")
    rows: list[tuple] = []

    def add(owner: str, pool: list[str], k: int, y0=2025, y1=2026):
        for _ in range(k):
            ts = f"{rng.randint(y0, y1)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
            rows.append((owner, ts, rng.choice(CHANNELS), rng.choice(RMS), rng.choice(pool)))

    # NHIỆM VỤ 4 (18/7): 544 → ~2000-2500 notes — nhân đều SCALE=4 mọi add() để GIỮ NGUYÊN
    # tỷ lệ pathology/nhóm (README §3: "pathology mới phải KHỚP sự thật đã có trong DB" — ở
    # đây không thêm pathology mới, chỉ scale đều cái cũ + pool template rộng hơn để đỡ lặp câu).
    SCALE = 4
    for c in CUSTOMERS:
        add(c, GENERIC, rng.randint(12 * SCALE, 22 * SCALE))
    for c in ("C002", "C008", "C019"):
        add(c, HOUSE_INTENT, 3 * SCALE, 2026, 2026)
    add("C005", CASHFLOW_RISK, 5 * SCALE, 2026, 2026)  # chuỗi rủi ro mềm đậm
    for c in ("C003", "C010"):
        add(c, COLLECTION, 4 * SCALE, 2026, 2026)
        add(c, CASHFLOW_RISK, 2 * SCALE, 2026, 2026)
    for b in ("B001", "B002", "B003", "B004", "B005"):
        add(b, GENERIC, 4 * SCALE)
    add("B001", CASHFLOW_RISK, 3 * SCALE, 2026, 2026)  # xưởng X — khớp C005
    rng.shuffle(rows)
    return rows


def embed_notes(db: sqlite3.Connection, rows: list[tuple]) -> bool:
    """Trả True nếu embed được. QA 18/7: env thiếu sentence-transformers/pyvi KHÔNG được làm
    chết cả pipeline (wiki + relations vẫn phải commit) — bắt ImportError, ghi rows KHÔNG
    embedding, báo rõ để lab tự cài rồi seed lại riêng bước này."""
    try:
        import numpy as np
        from pyvi.ViTokenizer import tokenize
        from sentence_transformers import SentenceTransformer
    except ImportError as e:
        for r in rows:
            db.execute("INSERT INTO interaction_notes(owner_id,ts,channel,rm,note_text,embedding)"
                       " VALUES (?,?,?,?,?,NULL)", r)
        n = db.execute("SELECT COUNT(*) FROM interaction_notes").fetchone()[0]
        print(f"notes: {n} rows, KHÔNG embedded (thiếu dep: {e}) — cài sentence-transformers+pyvi"
              f" rồi chạy lại seed_retrieval.py để phủ embedding, wiki/relations vẫn seed bình thường.")
        return False
    model = SentenceTransformer(EMB_MODEL)
    vecs = model.encode([tokenize(r[4]) for r in rows],
                        batch_size=64, show_progress_bar=False, normalize_embeddings=True)
    for r, v in zip(rows, vecs):
        db.execute("INSERT INTO interaction_notes(owner_id,ts,channel,rm,note_text,embedding)"
                   " VALUES (?,?,?,?,?,?)", (*r, np.asarray(v, np.float32).tobytes()))
    n = db.execute("SELECT COUNT(*) FROM interaction_notes").fetchone()[0]
    print(f"notes: {n} rows, embedded dim={vecs.shape[1]}")
    return True


# ─────────────────────── entity graph + assumptions ───────────────────────

def seed_relations(db: sqlite3.Connection) -> None:
    db.execute("DELETE FROM party_relations")
    edges = [
        ("C005", "B001", "owns", 60.0),        # Đức chủ Xưởng X (ca demo)
        ("C005", "B003", "owns", 25.0),        # + Dệt may Z (CIC 3)
        ("C013", "B002", "owns", 70.0),        # Lòng — chủ tịch 2 DN → trap trần nhóm
        ("C013", "B002", "chairman", None),
        ("C013", "B004", "owns", 55.0),
        ("C013", "B004", "chairman", None),
        ("C001", "C007", "guarantor", None),   # An bảo lãnh Hùng
        ("C002", "C004", "spouse", None),
    ]
    db.executemany("INSERT INTO party_relations VALUES (?,?,?,?)", edges)
    # nợ lớn cho B004 để trap nhóm hoạt động: L901 outstanding 8.000 tỷ (THÊM row, không sửa cũ)
    db.execute("INSERT OR REPLACE INTO loans(loan_id,owner_id,principal,outstanding,monthly_payment,status)"
               " VALUES ('L901','B004',9000000000000,8000000000000,90000000000,'active')")
    db.execute("INSERT OR REPLACE INTO assumptions(key,value,source,note) VALUES"
               " ('related_group_cap_pct','0.25','gia-thuyet-lab',"
               "  'trần dư nợ NHÓM khách liên quan = % vốn tự có (Luật TCTD — wiki tran-cho-vay)')")
    print(f"relations: {len(edges)} edges + loan L901 (B004 8.000 tỷ) + assumption related_group_cap_pct")


def main() -> None:
    if not WIKI.exists():
        sys.exit("wiki/ chưa có — chạy python3 seed/wiki_content.py trước")
    db = sqlite3.connect(DB)
    db.executescript(DDL)
    seed_wiki(db)
    rows = gen_notes(db)
    embed_notes(db, rows)
    seed_relations(db)
    db.commit()
    # validator phân bố tối thiểu
    for owner, exp in (("C005", 5), ("C002", 3)):
        n = db.execute("SELECT COUNT(*) FROM interaction_notes WHERE owner_id=?", (owner,)).fetchone()[0]
        assert n >= exp, f"{owner} notes {n} < {exp}"
    print("seed_retrieval OK")


if __name__ == "__main__":
    main()
