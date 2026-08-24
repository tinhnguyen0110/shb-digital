// CustomerGuarantees.tsx — S23 T23-1a-fe: bản GỌN cho khách, đọc CHUNG endpoint GET
// /api/agent-surface với bảng admin (AgentSurfaceView) nhưng chỉ lấy guarantees[].claim_vi —
// KHÔNG lộ tên tool/bảng/test (nội bộ, không dành cho cửa khách).
// ⚠️ CÂU CHỮ CUỐI KHÔNG PHẢI VIỆC CỦA FE — đây là lời hứa của ngân hàng với người dùng
// (hướng-ra-ngoài): team-lead soạn → sếp duyệt. Tiêu đề/khung chữ ở đây dùng placeholder RÕ RÀNG
// `[[WORDING-PENDING: ...]]` — nhìn phát biết chưa chốt, KHÔNG được lỡ ship. Chỉ build tầng dữ
// liệu + chỗ đặt chữ; KHÔNG chờ wording mới xong task (lệnh architect S23 kickoff, plan revision 2).
import { useEffect, useState } from 'react';
import { conversationApi } from '../api';
import type { AgentSurfaceGuarantee } from '../types';
import './CustomerGuarantees.css';

export function CustomerGuarantees() {
  const [claims, setClaims] = useState<string[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    conversationApi
      .getAgentSurface()
      .then((d) => {
        if (!alive) return;
        setClaims(d.guarantees.map((g: AgentSurfaceGuarantee) => g.claim_vi));
        setError(null);
      })
      .catch(() => { if (alive) setError('[[WORDING-PENDING: câu báo lỗi khi không tải được lời hứa — team-lead soạn]]'); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, []);

  // Lúc tải: hiện dòng ngắn thay vì im lặng (kể cả loading cũng không nên trông giống "khối rỗng").
  if (loading) return <div className="cg cg--loading">Đang tải…</div>;
  // Defensive: lỗi tải → hiện tử tế, KHÔNG ẩn khối (khách vẫn cần biết có tồn tại lời hứa, chỉ đang lỗi).
  if (error || !claims) {
    return (
      <div className="cg" role="alert">
        <div className="cg__title">[[WORDING-PENDING: tiêu đề khu vực này]]</div>
        <div className="cg__error">{error ?? '[[WORDING-PENDING: câu báo lỗi]]'}</div>
      </div>
    );
  }

  return (
    <div className="cg">
      <div className="cg__title">[[WORDING-PENDING: tiêu đề khu vực này — vd "Những điều chúng tôi KHÔNG làm"]]</div>
      {claims.length === 0 ? (
        <div className="cg__empty">[[WORDING-PENDING: câu khi chưa có bảo đảm nào được chứng minh — KHÔNG được ẩn khối này đi]]</div>
      ) : (
        <ul className="cg__list">
          {claims.map((claim) => (
            <li key={claim} className="cg__item">🔒 {claim}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
