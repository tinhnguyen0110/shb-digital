// stats/ShadowAgreement.tsx — S26 T26-2: ô "máy đề xuất X, người quyết Y — trùng bao nhiêu %".
// Đọc GET /api/stats/shadow-agreement (BE T24-3). SHAPE đối chiếu response THẬT (curl admin 25/8)
// + đọc `backend/app/orch/shadow_reviews.py` để biết `by_lane` (lúc curl nó đang RỖNG — không suy
// shape từ mảng rỗng, đó đúng gốc lần ráp lệch `tables_source` S23).
//
// LUẬT SỐNG CÒN của ô này (D-134 — mẫu số phải TỰ BÁO LÊN MÀN HÌNH):
//   Một tỉ lệ không kèm mẫu số là một lời nói dối lịch sự. "81%" trên 3 dòng và "81%" trên 3000
//   dòng là hai câu hoàn toàn khác nhau, mà nhìn thì y hệt. Nên mẫu số + các rổ BỊ LOẠI luôn hiện
//   cạnh con số, không giấu sau tooltip, không để người đọc phải đi hỏi.
//
// BA nhánh KHÁC NHAU, tuyệt đối không được gộp (mỗi cái là một sự thật khác hẳn):
//   1. `available=false`  → ĐỌC SỔ HỎNG. BE trả kèm toàn số 0; vẽ mấy số 0 đó lên là biến LỖI HẠ
//      TẦNG thành SỰ THẬT NGHIỆP VỤ ("sổ trống trơn"). Hiện lỗi, KHÔNG hiện con số nào.
//   2. `agreement_rate=null` (⟺ comparable_rows=0) → CHƯA CÓ DÒNG NÀO SO ĐƯỢC. Hiện "chưa đủ dữ
//      liệu so sánh". Hiện 0% ở đây là bịa ra kết luận "máy và người chưa bao giờ đồng ý" từ chỗ
//      KHÔNG CÓ DỮ LIỆU — sai theo hướng BÔI ĐEN, cũng tệ như sai theo hướng trấn an.
//   3. `agreement_rate=0` với comparable_rows>0 → 0% THẬT. Phải hiện 0%. Khác hẳn (2).
import { useEffect, useState } from 'react';
import { conversationApi } from '../../api';
import { ApiRequestError } from '../../api/client';
import type { ShadowAgreementResponse } from '../../types';
import './ShadowAgreement.css';

// Chú thích cho từng rổ loại trừ. `auto_no_human` là chỗ dễ đọc sai nhất nên câu chữ nói thẳng:
// NULL ở đó KHÔNG phải "người đồng ý", mà là "chưa từng có cơ chế để người lật".
const EXCLUDED_LABEL: Record<string, { title: string; hint: string }> = {
  auto_no_human: {
    title: 'Máy tự quyết, chưa ai lật',
    hint: 'Chưa từng có cơ chế để người lật một phiếu đã dùng — KHÔNG phải người xem rồi đồng ý.',
  },
  machine_silent: {
    title: 'Máy không có ý kiến',
    hint: 'Lane ngoài green/red — máy không đưa đề xuất nên không có gì để đối chiếu.',
  },
};

export function ShadowAgreement() {
  const [data, setData] = useState<ShadowAgreementResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    conversationApi
      .getShadowAgreement()
      .then((d) => { if (alive) { setData(d); setError(null); } })
      .catch((e: unknown) => {
        if (!alive) return;
        const msg = e instanceof ApiRequestError ? e.body?.message : null;
        setError(msg || 'Không tải được sổ đối chiếu bóng — thử tải lại. (Lỗi TẢI DỮ LIỆU, không phải "sổ chưa có gì".)');
      })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, []);

  if (loading) {
    return <Frame><div className="ct__empty">Đang tải sổ đối chiếu bóng…</div></Frame>;
  }
  // Lỗi API: KHÔNG render ô số rỗng — ô trống trông y như "chưa có dữ liệu", mà đây là chuyện khác.
  if (error || !data) {
    return <Frame><div className="ct__error" role="alert" data-testid="shadow-error">{error ?? 'Không tải được sổ đối chiếu bóng.'}</div></Frame>;
  }
  // available=false: BE đọc sổ hỏng và trả kèm toàn số 0 → tuyệt đối không vẽ số.
  if (!data.available) {
    return (
      <Frame>
        <div className="ct__error" role="alert" data-testid="shadow-unavailable">
          ⚠ Không đọc được sổ đối chiếu bóng ở phía backend. Các con số bên dưới sẽ KHÔNG hiển thị —
          &quot;không đọc được sổ&quot; khác hẳn &quot;sổ chưa có dòng nào&quot;, đừng đọc thành hệ chưa chạy. Báo backend.
        </div>
      </Frame>
    );
  }

  // `=== null`, KHÔNG dùng falsy (`!rate`): 0 là MỘT KẾT QUẢ THẬT (đo được, agreed=0 trên mẫu số
  // >0), còn null là KHÔNG CÓ DỮ LIỆU. Viết `!rate` là gộp hai thứ đó — và đó đúng là lỗi kinh
  // điển ở chỗ này (đã thử: đổi sang `!rate` thì test "rate=0 phải hiện 0%" chết ngay).
  const noData = data.agreement_rate === null;
  const excluded = Object.entries(data.excluded ?? {});
  const excludedTotal = excluded.reduce((s, [, n]) => s + (Number(n) || 0), 0);

  return (
    <Frame>
      <div className="shadow__top">
        <div className="shadow__rate-box">
          {noData ? (
            // KHÔNG hiện 0% — xem luật nhánh (2) đầu file.
            <div className="shadow__rate shadow__rate--nodata" data-testid="shadow-nodata">chưa đủ dữ liệu so sánh</div>
          ) : (
            <div className="shadow__rate" data-testid="shadow-rate">{fmtPct(data.agreement_rate as number)}</div>
          )}
          <div className="shadow__rate-label">máy đề xuất trùng người quyết</div>
        </div>

        {/* MẪU SỐ ngay cạnh con số — không có mẫu số thì tỉ lệ vô nghĩa (D-134) */}
        <div className="shadow__denom" data-testid="shadow-denominator">
          <div className="shadow__denom-line">
            Tính trên <b>{data.comparable_rows}</b> dòng so được
            <span className="shadow__denom-sub"> / tổng sổ {data.total_rows} dòng</span>
          </div>
          {!noData && (
            <div className="shadow__denom-line shadow__denom-line--sub">
              trùng {data.agreed} · lệch {data.disagreed}
            </div>
          )}
          {noData && (
            <div className="shadow__denom-line shadow__denom-line--sub">
              Chưa có dòng nào vừa có ý kiến của máy vừa có quyết định của người — nên chưa tính được tỉ lệ.
            </div>
          )}
        </div>
      </div>

      {data.by_lane.length > 0 && (
        <table className="ct__audit shadow__table" data-testid="shadow-bylane">
          <thead><tr><th>Máy đề xuất</th><th>So được</th><th>Trùng</th><th>Lệch</th></tr></thead>
          <tbody>
            {data.by_lane.map((r) => (
              <tr key={r.machine_lane}>
                <td className="shadow__lane">{r.machine_lane}</td>
                <td>{r.comparable}</td>
                <td>{r.agreed}</td>
                <td>{r.disagreed}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Rổ BỊ LOẠI — phần quan trọng nhất của ô này. Không có nó thì mẫu số trông như toàn bộ sổ. */}
      <div className="shadow__excluded" data-testid="shadow-excluded">
        <div className="shadow__excluded-title">
          Không vào mẫu số ({excludedTotal} dòng)
        </div>
        {excluded.length === 0 ? (
          <div className="shadow__excluded-item">(không có dòng nào bị loại)</div>
        ) : (
          excluded.map(([key, n]) => {
            const meta = EXCLUDED_LABEL[key];
            return (
              <div key={key} className="shadow__excluded-item">
                <b>{n}</b> — {meta ? meta.title : key}
                {/* rổ lạ (BE thêm sau) → vẫn hiện SỐ + tên khoá, không nuốt mất; chỉ thiếu chú thích */}
                <div className="shadow__excluded-hint">{meta ? meta.hint : 'Rổ mới chưa có chú thích ở giao diện — xem ghi chú của backend bên dưới.'}</div>
              </div>
            );
          })
        )}
      </div>

      {/* note do BE viết — PHẢI hiện nguyên văn, không tóm tắt lại (tóm tắt là làm nhẹ đúng chỗ
          không được phép làm nhẹ), không giấu sau tooltip. */}
      {data.note && <div className="shadow__note" data-testid="shadow-note">{data.note}</div>}
    </Frame>
  );
}

function Frame({ children }: { children: React.ReactNode }) {
  return (
    <div className="shadow">
      <div className="shadow__head">
        <span className="ct__section-title">Sổ đối chiếu bóng — máy vs người</span>
        <span className="shadow__head-sub">đo để biết có nên mở rộng phạm vi tự động hay không</span>
      </div>
      {children}
    </div>
  );
}

/** 0.8095 → "81%". Giữ 1 chữ số thập phân khi <10% để 0.4% không bị làm tròn thành 0%. */
function fmtPct(rate: number): string {
  const pct = rate * 100;
  if (pct > 0 && pct < 10) return `${pct.toFixed(1)}%`;
  return `${Math.round(pct)}%`;
}
