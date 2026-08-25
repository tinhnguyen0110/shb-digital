// embed/EmbedChat.tsx — S24 T24-4 phase 1: thân widget nhúng. Tái dùng ĐÚNG mảnh chat có sẵn
// (Composer · MessageBubble · StreamingMessageBubble · useConversationSSE · conversationApi) —
// KHÔNG kéo theo Canvas/SubAgentView/Lobby3D/stats, vì đó là chỗ three.js + recharts nằm và
// widget nhúng thì cân nặng là tính năng (đã soát: chuỗi phụ thuộc của 3 mảnh trên chỉ đụng
// react-markdown/remark-gfm; traceMetrics & costTransforms chỉ import KIỂU, bị xoá lúc build).
//
// Phạm vi phase 1 theo plan §T24-4 — HẸP có chủ ý: 1 ca hội thoại, hỏi/đáp streaming. KHÔNG
// sidebar nhiều ca, KHÔNG canvas/card, KHÔNG duyệt phiếu, KHÔNG chọn model. Thiếu cái gì là do
// plan chốt hẹp, không phải quên (mở rộng = phase sau, cần dispatch).
//
// Auth: dùng LUỒNG HIỆN CÓ, không đẻ cửa mới (plan: "KHÔNG auth mới").
//   - host truyền `token` → gắn Bearer (runtimeConfig), kể cả SSE (fetch-stream).
//   - không truyền → dựa cookie phiên; chưa đăng nhập thì widget hiện form OTP gọn gọi ĐÚNG
//     2 endpoint sẵn có (`otpRequest`/`otpVerify`). Không dùng lại `Login.tsx` vì nó là màn
//     landing đầy đủ (nút Google, fetch providers, layout toàn trang) — nhét vào khung 380px là
//     sai chỗ; đây là deviation CÓ CHỦ Ý, ghi ở báo cáo.

import { useCallback, useEffect, useRef, useState } from 'react';
// S27 T27-2: API + config lấy theo ROOT (context), không đọc biến toàn cục nữa → 2 widget khác
// apiBase/token trên cùng trang không còn giẫm nhau.
import { useApi, useApiConfig, useIsCrossOrigin } from '../api/ApiContext';
import { clearConvId, loadConvId, saveConvId } from './convStore';
import { useConversationSSE } from '../hooks/useConversationSSE';
import { Composer } from '../components/Composer';
import { MessageBubble, StreamingMessageBubble, type StreamingBubble } from '../components/MessageBubble';
import { CustomerGuaranteesBar } from '../components/CustomerGuarantees';
import { upsertById, describeError } from '../workspaceUtil';
import type { AuthUser, Message } from '../types';

export type EmbedTheme = 'light' | 'dark' | 'auto';

export interface EmbedChatProps {
  title?: string;
  /** host đã truyền token → bỏ qua bước đăng nhập trong widget */
  hasToken: boolean;
  /** S25 T25-4(1): host chỉ đích danh ca cần gắn vào. Sai/không tồn tại → BÁO LỖI RÕ (xem restore). */
  convId?: string;
  /** S25 T25-4(2): 'auto' = theo máy người xem (hành vi cũ, mặc định). */
  theme?: EmbedTheme;
}

export function EmbedChat({ title = 'Trợ lý SHB', hasToken, convId: hostConvId, theme = 'auto' }: EmbedChatProps) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [booting, setBooting] = useState(true);
  const [convId, setConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [streaming, setStreaming] = useState<StreamingBubble | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // S27 T27-3: bề mặt của ca đang gắn, nếu KHÁC 'embed' (null = không cảnh báo)
  const [surfaceNote, setSurfaceNote] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const conversationApi = useApi();
  const apiConfig = useApiConfig();

  // Chặn SỚM và NÓI RÕ: BE chưa có CORS (đo 24/8) → apiBase khác origin thì trình duyệt chặn.
  // Thà báo thẳng còn hơn để người nhúng nhìn widget im lặng rồi đoán (D-128).
  const crossOrigin = useIsCrossOrigin();

  useEffect(() => {
    if (crossOrigin) { setBooting(false); return; }
    let alive = true;
    conversationApi
      .me()
      .then((r) => { if (alive) setUser(r.user); })
      .catch(() => { if (alive) setUser(null); })
      .finally(() => { if (alive) setBooting(false); });
    return () => { alive = false; };
  }, [crossOrigin]);

  // Gắn ca: (a) host chỉ đích danh `convId`, hoặc (b) khôi phục ca cũ từ localStorage sau reload.
  // HAI NGUỒN, HAI CÁCH XỬ KHI CA CHẾT — cố ý khác nhau:
  //   host truyền  → hiện LỖI RÕ (host cấu hình sai; nuốt đi là để họ ngồi đoán vì sao widget trống)
  //   khôi phục    → IM LẶNG mở ca mới (cache của chính mình, cũ/bị xoá là chuyện thường; dí lỗi vào
  //                  mặt khách chỉ vì cache hết hạn là sai đối tượng)
  // Kiểm ca còn sống TRƯỚC khi set convId, thay vì để SSE mở rồi 404 → vòng reconnect câm.
  useEffect(() => {
    if (crossOrigin || booting) return;
    if (!hasToken && !user) return; // chưa đăng nhập thì chưa gắn ca
    if (convId) return; // đã có ca rồi

    const base = apiConfig.apiBase;
    const restored = hostConvId ? null : loadConvId(base);
    const target = hostConvId ?? restored;
    if (!target) return;

    let alive = true;
    conversationApi
      .getConversation(target)
      .then((state) => {
        if (!alive) return;
        setConvId(target);
        setMessages(state.messages ?? []);
        saveConvId(base, target); // gia hạn TTL khi thật sự dùng lại được
        // S27 T27-3 — ca gắn vào có thể thuộc BỀ MẶT KHÁC. `surface` nằm LỒNG trong
        // `conversation` (D-149), không ở top-level của full-state.
        // Bề mặt là thuộc tính lúc SINH ca, không sửa được ⇒ ca 'full' hiển thị trong widget thì
        // trợ lý vẫn dùng prompt của bản đầy đủ và có thể mời khách "xem tờ trình trên canvas" —
        // thứ KHÔNG TỒN TẠI ở đây. Báo 1 dòng để khách khỏi đi tìm; KHÔNG chặn dùng.
        //
        // CHỈ cảnh báo khi surface BIẾT CHẮC và khác 'embed'. Thiếu/null (server cũ, cột chưa
        // backfill) → IM: suy "thiếu ⇒ full" là khẳng định từ dữ liệu không có, đúng thứ D-128 cấm;
        // mà cảnh báo này là tiện ích chứ không phải cảnh báo an toàn, nên chưa biết thì đừng đoán.
        // Đọc qua `string | undefined` chứ KHÔNG tin kiểu khai `'full'|'embed'`: kiểu là LỜI KHAI
        // của hợp đồng, không phải bảo đảm lúc chạy — server cũ trả thiếu, hoặc BE thêm giá trị
        // thứ ba, thì cái khai đó thành nói dối (đúng bài `tables_possibly_incomplete` S23).
        const surface = state.conversation?.surface as string | undefined;
        setSurfaceNote(typeof surface === 'string' && surface !== '' && surface !== 'embed' ? surface : null);
      })
      .catch(() => {
        if (!alive) return;
        if (hostConvId) {
          setError(`Không mở được ca "${hostConvId}" — ca không tồn tại hoặc tài khoản hiện tại không có quyền xem. Kiểm lại tham số convId khi gọi mount().`);
        } else {
          clearConvId(base); // ca cũ chết → quên nó đi, mở ca mới, không làm phiền khách
        }
      });
    return () => { alive = false; };
  }, [crossOrigin, booting, hasToken, user, convId, hostConvId]);

  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, streaming]);

  useConversationSSE(convId, {
    applyFullState: (state) => setMessages(state.messages ?? []),
    appendText: (turnId, chunk) =>
      setStreaming((prev) => (prev && prev.turnId === turnId ? { ...prev, text: prev.text + chunk } : { turnId, text: chunk })),
    // Chốt lượt: PHẢI ghim câu trả lời thành message thật, không chỉ tắt bubble streaming.
    // Bug bắt được lúc verify Chrome 24/8: bản đầu chỉ `setStreaming(null)` → chữ vừa stream xong
    // BIẾN MẤT, khung chat còn trơ mỗi câu hỏi của người dùng (test không thấy vì test không chạy
    // trọn vòng stream→done). Cùng cách xử với app thường (useWorkspaceController.turnDone):
    // DB là nguồn sự thật, nhưng ghim tạm full_text để không "mất chữ" giữa 2 event.
    turnDone: (turnId, fullText) => {
      setStreaming(null);
      setBusy(false);
      if (!fullText.trim()) return;
      setMessages((prev) => {
        const last = prev[prev.length - 1];
        if (last && last.sender === 'assistant' && last.content === fullText) return prev; // đã có → không nhân đôi
        return upsertById(prev, {
          id: `local_${turnId}`,
          conv_id: last?.conv_id ?? '',
          ts: new Date().toISOString(),
          sender: 'assistant',
          content: fullText,
          meta: null,
        } as Message);
      });
    },
    upsertTask: () => { /* phase 1 không hiện tiến trình đội — plan chốt hẹp */ },
    // status='failed' PHẢI hiện thành lỗi nhìn thấy được. Bản đầu chỉ tắt busy → lượt hỏng mà
    // widget im như không có gì (app thường có dòng "Lượt xử lý gặp lỗi", widget thì không) —
    // đúng kiểu hỏng-mà-trông-bình-thường, loại nguy hiểm nhất. Playbook FE cũng bắt buộc mọi
    // view có trạng thái lỗi, không chỉ loading/empty.
    setConversationStatus: (status) => {
      if (status !== 'running') setBusy(false);
      if (status === 'failed') setError('Lượt xử lý gặp lỗi — thử hỏi lại. (Câu trả lời phía trên, nếu có, là phần chạy được trước khi lỗi.)');
    },
    upsertCard: () => { /* không canvas ở phase 1 */ },
    approvalDecided: () => { /* không duyệt phiếu ở phase 1 */ },
    addTrace: () => { /* không trace ở phase 1 */ },
  });

  const send = useCallback(
    (text: string) => {
      setError(null);
      setBusy(true);
      // ca chưa có → tạo rồi gửi (lazy-create, giống app thường: không đẻ ca rỗng khi người ta chỉ mở widget)
      const ensure = convId
        ? Promise.resolve(convId)
        // S25 T25-5: khai bề mặt 'embed' → MAIN dùng prompt variant cho bề mặt hẹp (không mời
        // "xem tờ trình trên canvas" — widget không có canvas). FE chỉ GỬI, không rẽ nhánh theo nó.
        : conversationApi.createConversation('Ca nhúng', undefined, undefined, 'embed').then((c) => { setConvId(c.id); return c.id; });

      ensure
        .then((id) => {
          // Gia hạn TTL ở MỖI lần gửi: mốc 30' đếm từ lần chạm cuối, không phải từ lúc tạo ca —
          // đang trò chuyện dở mà bị cắt vì "ca tạo quá 30 phút" là đúng thứ cần tránh.
          saveConvId(apiConfig.apiBase, id);
          setMessages((prev) =>
            upsertById(prev, {
              id: `local_${Date.now()}`, conv_id: id, ts: new Date().toISOString(), sender: 'user', content: text,
            } as Message),
          );
          return conversationApi.sendChat(id, text);
        })
        .catch((e: unknown) => {
          setBusy(false);
          setError(describeError(e, 'Không gửi được câu hỏi — thử lại.'));
        });
    },
    [convId],
  );

  if (crossOrigin) {
    return (
      <Shell title={title} theme={theme}>
        <div className="shb-embed__alert" role="alert" data-testid="embed-crossorigin">
          <b>Chưa nhúng được từ tên miền khác.</b> Backend chưa bật CORS nên trình duyệt sẽ chặn mọi
          yêu cầu từ trang này. Phase 1 chỉ chạy khi trang nhúng và API <b>cùng origin</b> (hoặc đi
          qua proxy cùng origin). Bỏ <code>apiBase</code> để dùng đường tương đối, hoặc đặt proxy
          <code>/api</code> ở phía host.
        </div>
      </Shell>
    );
  }

  if (booting) {
    return <Shell title={title} theme={theme}><div className="shb-embed__state">Đang kết nối…</div></Shell>;
  }

  if (!hasToken && !user) {
    return (
      <Shell title={title} theme={theme}>
        <OtpLogin onDone={setUser} />
      </Shell>
    );
  }

  return (
    <Shell title={title} theme={theme} who={user?.username}>
      {surfaceNote && (
        <div className="shb-embed__note" data-testid="embed-surface-note">
          Ca này thuộc bề mặt đầy đủ ({surfaceNote}) — một số hướng dẫn của trợ lý có thể nhắc tới
          màn hình không có ở đây. Vẫn trò chuyện bình thường được.
        </div>
      )}
      <div className="shb-embed__messages" ref={scrollRef} data-testid="embed-messages">
        {messages.length === 0 && !streaming && (
          <div className="shb-embed__hint">Hỏi một câu để bắt đầu — ví dụ “Tôi muốn vay mua nhà, cần gì?”.</div>
        )}
        {/* T28-7: widget nhúng là cửa KHÁCH theo định nghĩa (nhúng lên web công khai của ngân
            hàng) → không phơi ⚙model/⏱/💰/🔢 y như màn khách trong app. Cùng một luật, hai cửa. */}
        {messages.map((m) => <MessageBubble key={m.id} msg={m} showMetrics={false} />)}
        {streaming && <StreamingMessageBubble bubble={streaming} />}
        {busy && !streaming && <div className="shb-embed__state" data-testid="embed-thinking">Trợ lý đang xử lý…</div>}
      </div>
      {error && <div className="shb-embed__alert" role="alert">{error}</div>}
      <Composer placeholder="Nhập câu hỏi…" onSend={send} disabled={busy} />
      {/* T28-11: widget nhúng là cửa KHÁCH → cùng dòng cam kết, cùng hành vi. `inline` bắt buộc:
          hộp phủ phải NẰM TRONG gốc widget, vì CSS widget bị bọc `.shb-embed` lúc build — thoát ra
          ngoài là mất sạch style trên trang host (đúng bài học S24, chiều ngược lại). */}
      <CustomerGuaranteesBar inline />
    </Shell>
  );
}

// theme='auto' → KHÔNG gắn data-shb-theme, để CSS chạy nhánh @media prefers-color-scheme (hành vi
// cũ, không đổi gì cho ai đang dùng). 'light'/'dark' → gắn attr, CSS ưu tiên hơn @media.
function Shell({ title, who, theme = 'auto', children }: { title: string; who?: string; theme?: EmbedTheme; children: React.ReactNode }) {
  return (
    <div className="shb-embed" {...(theme === 'auto' ? {} : { 'data-shb-theme': theme })}>
      <div className="shb-embed__head">
        <span className="shb-embed__title">{title}</span>
        {who && <span className="shb-embed__who">{who}</span>}
      </div>
      {children}
    </div>
  );
}

// Form OTP gọn — gọi ĐÚNG 2 endpoint sẵn có, không cửa auth mới (plan cấm).
function OtpLogin({ onDone }: { onDone: (u: AuthUser) => void }) {
  const conversationApi = useApi(); // S27 T27-2: cùng bộ API với root cha, không phải singleton
  const [step, setStep] = useState<'email' | 'code'>('email');
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const requestCode = () => {
    if (!email.trim() || busy) return;
    setBusy(true); setErr(null);
    conversationApi
      .otpRequest(email.trim())
      .then(() => setStep('code'))
      .catch((e: unknown) => setErr(describeError(e, 'Không gửi được mã — thử lại.')))
      .finally(() => setBusy(false));
  };

  const verify = () => {
    if (!code.trim() || busy) return;
    setBusy(true); setErr(null);
    conversationApi
      .otpVerify(email.trim(), code.trim())
      .then((r: { user: AuthUser }) => onDone(r.user))
      .catch((e: unknown) => setErr(describeError(e, 'Mã không đúng hoặc đã hết hạn.')))
      .finally(() => setBusy(false));
  };

  return (
    <div className="shb-embed__login" data-testid="embed-login">
      <div className="shb-embed__login-title">Đăng nhập để trò chuyện</div>
      {step === 'email' ? (
        <>
          <input
            className="shb-embed__input" type="email" placeholder="email@example.com" value={email}
            onChange={(e) => setEmail(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') requestCode(); }}
            aria-label="Email" data-testid="embed-email"
          />
          <button className="shb-embed__btn" type="button" onClick={requestCode} disabled={busy || !email.trim()} data-testid="embed-send-code">
            {busy ? 'Đang gửi…' : 'Gửi mã'}
          </button>
        </>
      ) : (
        <>
          <input
            className="shb-embed__input" inputMode="numeric" placeholder="Mã 6 số" value={code}
            onChange={(e) => setCode(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') verify(); }}
            aria-label="Mã OTP" data-testid="embed-code"
          />
          <button className="shb-embed__btn" type="button" onClick={verify} disabled={busy || !code.trim()} data-testid="embed-verify">
            {busy ? 'Đang kiểm tra…' : 'Xác nhận'}
          </button>
          <button className="shb-embed__link" type="button" onClick={() => { setStep('email'); setCode(''); setErr(null); }}>
            Đổi email
          </button>
        </>
      )}
      {err && <div className="shb-embed__alert" role="alert">{err}</div>}
    </div>
  );
}
