// components/Login.tsx — màn đăng nhập (CONTRACT §1 · D-19). onSuccess trả AuthUser cho App gate
// vào Workspace. Login thành công → cookie httponly shb_token do server set (credentials:'include')
// → mọi call sau authenticated.
//
// S19 T19-3 (dispatch update #2 — CHỐT CUỐI, user chốt trực tiếp): Login = ĐÚNG 2 CỬA, không hơn.
// 1) OTP email (chính, mặc định — cả khách LẪN nhân viên ngân hàng đều vào bằng OTP; account ghim
//    admin-demo@example.test có role=admin gắn sẵn ở BE, FE không phân biệt gì thêm). 2) Google.
// KHÔNG còn form user/pass (kể cả bản thu gọn "Đăng nhập nội bộ" của update #1 — đã HUỶ). KHÔNG
// còn form đăng ký password khách (API `register`/`login` vẫn sống ở api/client.ts cho
// tests/bench khác — chỉ bỏ MẶT UI ở đây). Khách mới → OTP/Google → form intake D-57 gắn hồ sơ
// sau trong chat (không đổi).
import { useState, type FormEvent } from 'react';
import { conversationApi, USE_MOCK_API } from '../api';
import { ApiRequestError } from '../api/client';
import type { AuthUser } from '../types';
import './Login.css';

// googleEnabled do CALLER (Landing) prefetch + truyền — Login KHÔNG tự fetch (chống flaky
// layout-shift T11-4: nếu Login tự fetch lúc mount-trong-modal, nút Google nhảy vào SAU khi modal
// đã paint). undefined = provider đang tải (reserve chỗ, chưa hiện nút); true = hiện nút Google;
// false = ẩn (fail-closed / server tắt google).
// S19 T19-3: lỗi verify — backend (T19-1) collapse MỌI lý do fail (hết hạn/sai/dùng rồi/vượt
// attempt-cap) về CÙNG code `otp_invalid` để chống oracle. FE giữ nguyên tắc đó: hardcode ĐÚNG
// MỘT câu, KHÔNG dùng body.message của lỗi này (dù BE có gửi gì) — tránh lỡ tay tái mở oracle nếu
// BE sau này đổi message theo nhánh. Các mã lỗi KHÁC (bad_email/otp_rate_limited/
// otp_channel_unavailable) hiện NGUYÊN message+hint từ server — đó là thông tin CỐ Ý cho biết
// (rate-limit, kênh gửi chưa cấu hình…), không phải oracle về đúng/sai code.
const OTP_INVALID_MESSAGE = 'Mã không đúng hoặc đã hết hạn.';
// DF-A-03 (giữ nguyên regex đã dùng trước đây cho email đăng ký) — dùng cho email OTP.
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function otpErrorMessage(err: unknown, fallback: string): string {
  if (err instanceof ApiRequestError && err.body) {
    if (err.body.code === 'otp_invalid') return OTP_INVALID_MESSAGE;
    return err.body.hint ? `${err.body.message} — ${err.body.hint}` : err.body.message;
  }
  return fallback;
}

export function Login({ onSuccess, googleEnabled }: { onSuccess: (user: AuthUser) => void; googleEnabled?: boolean }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [otpStep, setOtpStep] = useState<'email' | 'code'>('email'); // T19-3: 2 bước — nhập email → nhập mã
  const [otpEmail, setOtpEmail] = useState('');

  // UNCONTROLLED form: đọc value từ FormData lúc submit (không giữ state per-keystroke). Chuẩn
  // HTML form → hoạt động đồng nhất với người gõ, password-manager autofill, và automation tool
  // (React controlled input bỏ lỡ input event do các nguồn này set value trực tiếp).
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (busy) return;
    const form = new FormData(e.currentTarget);

    if (otpStep === 'email') {
      const email = String(form.get('otp_email') ?? '').trim();
      if (!email || !EMAIL_RE.test(email)) { setError('Nhập email hợp lệ.'); return; }
      requestOtpCode(email);
      return;
    }
    // T19-3 bước 2: nhập mã 6 số → POST /otp/verify. Đọc code qua FormData (string, KHÔNG cast số —
    // "000000" hợp lệ, Number('000000')===0 vẫn đúng giá trị nhưng String(0)!=='000000' nếu lỡ cast
    // rồi format lại — giữ nguyên chuỗi tránh mọi rủi ro đó).
    const code = String(form.get('otp_code') ?? '').trim();
    if (!code) { setError('Nhập mã 6 số đã gửi tới email.'); return; }
    setBusy(true);
    setError(null);
    conversationApi
      .otpVerify(otpEmail, code)
      .then((res) => onSuccess(res.user))
      .catch((err: unknown) => setError(otpErrorMessage(err, 'Xác thực thất bại — thử lại.')))
      .finally(() => setBusy(false));
  };

  // T19-3 bước 1: nhập email → POST /otp/request → LUÔN {ok:true} nếu email đúng format (chống
  // enumeration — server không tiết lộ email có tồn tại hay không). Lỗi CÓ THỂ xảy ra ở bước này:
  // bad_email (format sai) / otp_rate_limited / otp_channel_unavailable (ca lab không SMTP + email
  // ngoài account ghim) — hiện NGUYÊN message+hint, đây là các lỗi có-chủ-đích cho biết, không phải oracle.
  const requestOtpCode = (email: string) => {
    setBusy(true);
    setError(null);
    conversationApi
      .otpRequest(email)
      .then(() => { setOtpEmail(email); setOtpStep('code'); })
      .catch((err: unknown) => setError(otpErrorMessage(err, 'Gửi mã thất bại — thử lại.')))
      .finally(() => setBusy(false));
  };

  const backToEmail = () => { setOtpStep('email'); setError(null); };
  const resendOtp = () => { if (!busy && otpEmail) requestOtpCode(otpEmail); };

  return (
    <div className="login">
      <form className="login__card" onSubmit={submit}>
        <div className="login__brand">
          <span className="login__logo">G</span>
          <div>
            <div className="login__title">Digital Expert Guild</div>
            <div className="login__sub">Đội chuyên gia số ngân hàng — BANK Digital</div>
          </div>
        </div>

        {USE_MOCK_API && <div className="login__mockflag">● MOCK API — mọi credential đều vào được</div>}

        {/* Bước 1 nhập email, bước 2 nhập mã 6 số. key=otpStep để input reset sạch khi chuyển bước
           (uncontrolled — không giữ value cũ lẫn giữa 2 field khác nhau). */}
        {otpStep === 'email' && (
          <label className="login__field" key="otp-email">
            <span>Email</span>
            <input name="otp_email" type="text" autoComplete="email" aria-label="Email nhận mã" placeholder="name@domain.com" autoFocus />
          </label>
        )}
        {otpStep === 'code' && (
          <>
            <div className="login__otp-sentto">Đã gửi mã tới <b>{otpEmail}</b>.</div>
            <label className="login__field" key="otp-code">
              <span>Mã 6 số</span>
              {/* type="text" (KHÔNG "number") — "000000" hợp lệ (zero-pad), input number sẽ nuốt số 0 đầu.
                 inputMode="numeric" vẫn bật bàn phím số trên mobile mà không ép kiểu dữ liệu. */}
              <input
                name="otp_code"
                type="text"
                inputMode="numeric"
                maxLength={6}
                autoComplete="one-time-code"
                aria-label="Mã 6 số"
                placeholder="000000"
                autoFocus
              />
            </label>
            <div className="login__otp-actions">
              <button type="button" className="login__otp-link" onClick={backToEmail} disabled={busy}>← Đổi email</button>
              <button type="button" className="login__otp-link" onClick={resendOtp} disabled={busy}>Gửi lại mã</button>
            </div>
          </>
        )}

        {error && <div className="login__error" role="alert">{error}</div>}

        <button className="btn btn--primary login__submit" type="submit" disabled={busy}>
          {busy
            ? (otpStep === 'email' ? 'Đang gửi mã…' : 'Đang xác thực…')
            : (otpStep === 'email' ? 'Gửi mã' : 'Xác nhận & vào')}
        </button>

        {/* Khối Google — chỉ ở bước nhập-email (bước nhập-mã đang giữa chừng xác thực, Google
           không phải lối thoát hợp lý). undefined (đang tải providers) → RESERVE chỗ (skeleton
           cùng chiều cao nút thật) để khi resolved không đẩy layout (chống flaky T11-4). */}
        {otpStep === 'email' && (googleEnabled === undefined ? (
          <div className="login__google-reserve" data-testid="login-google-reserve" aria-hidden="true">
            <div className="login__divider"><span>hoặc</span></div>
            <div className="login__google login__google--skeleton" />
          </div>
        ) : googleEnabled ? (
          <>
            <div className="login__divider"><span>hoặc</span></div>
            {/* Google sign-in chuẩn: logo G 4-màu inline SVG (KHÔNG asset remote — CSP/offline-safe),
               nút trắng viền + chữ. Full-page redirect /google/start → Google → callback set cookie →
               về FE (App boot-check /me). Khách mới = cùng flow (Google tự tạo tài khoản). */}
            <a className="login__google" href="/api/auth/google/start" data-testid="login-google">
              <svg className="login__google-icon" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.27-4.74 3.27-8.1z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84A11 11 0 0 0 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.1a6.6 6.6 0 0 1 0-4.2V7.06H2.18a11 11 0 0 0 0 9.88l3.66-2.84z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1A11 11 0 0 0 2.18 7.06l3.66 2.84C6.71 7.31 9.14 5.38 12 5.38z"/>
              </svg>
              Đăng nhập với Google
            </a>
          </>
        ) : null)}

        {otpStep === 'email' && (
          <div className="login__hint">Demo: <b>tester@example.test</b> — mã cố định <b>111111</b> (không cần hộp thư thật)</div>
        )}
      </form>
    </div>
  );
}
