// CustomerGuarantees.tsx — "lời hứa" hướng-ra-khách.
//
// S28 T28-11 (LỆNH SẾP, team-lead chốt bố cục): TRƯỚC ĐÂY là khối 6 câu to đặt ở ĐẦU cột chat —
// nó CHE MẤT phần hội thoại, tức là thứ dựng lên để trấn an khách lại lấy chỗ của việc khách đến
// để làm. Nay theo pattern ChatGPT ("ChatGPT can make mistakes…"): **một dòng nhỏ, chữ mờ, nằm
// ngay dưới ô nhập**; bấm mới mở hộp xem ĐỦ 6 câu nguyên văn.
//
// LUẬT SỐNG CÒN CỦA DÒNG NHỎ: vế chữ tĩnh KHÔNG phụ thuộc API. API 403/hỏng/`draft` thì dòng vẫn
// đứng nguyên — khách vẫn thấy lời cam kết chung; chỉ khi BẤM MỞ mới gặp câu lỗi-tải. Để dòng biến
// mất theo lỗi mạng là biến sự cố kỹ thuật thành "ngân hàng chẳng hứa gì".
//
// S28 T28-6: nguồn dữ liệu là `GET /api/agent-surface/customer` — ENDPOINT RIÊNG cho cửa khách,
// KHÔNG phải bản admin. Trước đây gọi nhầm bản admin ⇒ khách luôn 403 ⇒ luôn rơi nhánh lỗi, mà
// nhánh lỗi lúc đó còn là chữ `[[WORDING-PENDING]]`: giàn giáo nội bộ hiện to nhất màn khách suốt
// 5 sprint (T28-1 P1-1 đo được).
//
// CÂU CHỮ hướng-ra-khách KHÔNG PHẢI việc FE tự quyết: các chuỗi dưới đây là bản team-lead chốt
// (thẩm quyền wording sếp đã uỷ). Muốn đổi → hỏi team-lead, đừng sửa tại chỗ.
import { useCallback, useEffect, useRef, useState } from 'react';
import { useApi } from '../api/ApiContext';
import './CustomerGuarantees.css';

const TITLE = 'Cam kết an toàn của trợ lý';
const BAR_TEXT = 'Trợ lý làm việc trong giới hạn ngân hàng cho phép';
const BAR_LINK = 'Xem cam kết an toàn';
// Được phép nói "vẫn được thi hành" vì phanh nằm SERVER-SIDE, không phụ thuộc việc màn này tải
// được hay không — đúng luật "lời hứa chỉ nói điều có cơ chế KIỂM".
const LOAD_ERROR =
  'Chưa tải được nội dung cam kết. Anh/chị tải lại trang để xem — các giới hạn an toàn của trợ lý vẫn được hệ thống thi hành bình thường.';

interface Props {
  /**
   * Widget nhúng: hộp phủ NẰM TRONG khung widget (`position:absolute`) thay vì phủ toàn màn.
   * Không phải chuyện thẩm mỹ — CSS của widget bị bọc `.shb-embed` lúc build (`embed/scopeCss.ts`),
   * nên hộp mà thoát ra ngoài gốc widget sẽ MẤT TOÀN BỘ STYLE trên trang host.
   */
  inline?: boolean;
}

export function CustomerGuaranteesBar({ inline = false }: Props) {
  const api = useApi(); // per-root (S27 T27-2) — widget nhúng phải dùng apiBase/token CỦA CHÍNH NÓ
  const [open, setOpen] = useState(false);
  const [claims, setClaims] = useState<string[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false); // đã gọi API xong ít nhất 1 lần (kể cả lỗi)
  const btnRef = useRef<HTMLButtonElement | null>(null);
  const boxRef = useRef<HTMLDivElement | null>(null);

  // Gọi API LÚC MỞ, không phải lúc mount: dòng nhỏ không cần dữ liệu để hiện (xem luật trên), nên
  // nạp sẵn cho mọi khách chỉ để phục vụ số ít người bấm là phí một request mỗi lần vào màn.
  const load = useCallback(() => {
    setLoading(true);
    api
      .getCustomerGuarantees()
      .then((d) => {
        // Amendment T28-6 (team-lead chốt phương án (b) FAIL-CLOSED): `wording_status` KHÁC
        // 'approved' (draft/rỗng/thiếu/lạ) → coi như CHƯA CÓ NỘI DUNG, đi nhánh lỗi. So sánh CHẶT
        // với 'approved' chứ không phải "khác 'draft'": giá trị lạ phải đóng, không được mở.
        if (d.wording_status !== 'approved') {
          setClaims(null);
          setError(LOAD_ERROR);
          return;
        }
        setClaims((d.guarantees ?? []).map((g) => g.claim_vi).filter((s) => typeof s === 'string' && s.trim() !== ''));
        setError(null);
      })
      .catch(() => {
        setClaims(null);
        setError(LOAD_ERROR);
      })
      .finally(() => {
        setLoading(false);
        setLoaded(true);
      });
  }, [api]);

  const openBox = () => {
    setOpen(true);
    if (!loaded && !loading) load();
  };
  const closeBox = useCallback(() => {
    setOpen(false);
    btnRef.current?.focus(); // trả tiêu điểm về đúng chỗ vừa bấm (bàn phím không bị ném về đầu trang)
  }, []);

  // Esc đóng + đưa tiêu điểm vào hộp khi mở. Click ra ngoài xử ở lớp phủ (onClick backdrop).
  useEffect(() => {
    if (!open) return;
    boxRef.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') closeBox(); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [open, closeBox]);

  return (
    <>
      {/* Dòng nhỏ: LUÔN hiện, không rẽ nhánh theo trạng thái API (xem luật đầu file).
          KHÔNG role="alert" — đây là chữ nền, không phải cảnh báo (T28-11 ý 6). */}
      <div className="cgbar" data-testid="cg-bar">
        <span className="cgbar__text">{BAR_TEXT}</span>
        <span className="cgbar__dot" aria-hidden="true"> · </span>
        <button ref={btnRef} type="button" className="cgbar__link" onClick={openBox} data-testid="cg-bar-open">
          {BAR_LINK}
        </button>
      </div>

      {open && (
        <div
          className={`cgm${inline ? ' cgm--inline' : ''}`}
          data-testid="cg-modal-backdrop"
          onClick={(e) => { if (e.target === e.currentTarget) closeBox(); }}
        >
          <div
            className="cgm__box"
            role="dialog"
            aria-modal="true"
            aria-labelledby="cgm-title"
            tabIndex={-1}
            ref={boxRef}
            data-testid="cg-modal"
          >
            <div className="cgm__head">
              <div className="cgm__title" id="cgm-title">{TITLE}</div>
              <button type="button" className="cgm__close" onClick={closeBox} aria-label="Đóng" data-testid="cg-modal-close">✕</button>
            </div>

            {loading && <div className="cgm__loading">Đang tải…</div>}

            {/* Lỗi/`draft`/rỗng đi CHUNG một nhánh: với khách cả ba đều là "chưa hiện được nội
                dung", và câu đã duyệt đúng cho cả ba (phanh vẫn chạy server-side). role="alert"
                GIỮ ở đây — đúng chỗ cần đọc-lên cho trình đọc màn hình (T28-11 ý 6). */}
            {!loading && (error || !claims || claims.length === 0) && (
              <div className="cgm__error" role="alert">{error ?? LOAD_ERROR}</div>
            )}

            {!loading && !error && claims && claims.length > 0 && (
              <ul className="cgm__list">
                {claims.map((claim) => (
                  <li key={claim} className="cgm__item">🔒 {claim}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </>
  );
}
