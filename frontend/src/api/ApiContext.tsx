// api/ApiContext.tsx — S27 T27-2 (embed phase 3a): cái seam biến "một cấu hình cho cả trang"
// thành "mỗi root một cấu hình".
//
// VÌ SAO CẦN: trước đây `apiBase`/`token` nằm ở biến module-global, nên mount widget thứ 2 là ghi
// đè cấu hình của widget thứ nhất — widget cũ âm thầm bắn request sang backend/danh tính của
// widget mới (đo được ở S25). Phase 2a phải chặn bằng guard "khác cấu hình → NÉM". Giờ mỗi root
// mang bộ API của chính nó nên không còn gì để giẫm, guard đó hết lý do tồn tại.
//
// GIÁ TRỊ MẶC ĐỊNH = đúng bộ API cũ (đọc runtimeConfig toàn cục). Nghĩa là app chính KHÔNG có
// Provider nào bọc ngoài mà vẫn chạy y hệt trước — 0 call-site phải sửa, 0 test cũ phải đổi.

import { createContext, useContext, useMemo } from 'react';
import { conversationApi, type ConversationApi } from './index';
import { getRuntimeConfig, isCrossOriginFor, type RuntimeConfig } from './runtimeConfig';

export interface ApiRuntime {
  api: ConversationApi;
  config: RuntimeConfig;
}

// Default là `null` chứ KHÔNG phải một object dựng sẵn — có lý do đo được: nếu chốt sẵn
// `config: getRuntimeConfig()` thì nó chụp ảnh config ĐÚNG LÚC NẠP MODULE, nên ai gọi
// `setRuntimeConfig()` sau đó (đường cũ, còn dùng trong test) sẽ thấy config đông cứng — hỏng âm
// thầm. Để null rồi giải ở từng hook ⇒ không-Provider vẫn đọc global SỐNG, đúng hành vi cũ.
// (Bug này lộ ra vì test cross-origin cũ chuyển sang đỏ — giữ test cũ có giá là ở chỗ đó.)
const ApiContext = createContext<ApiRuntime | null>(null);

function useRuntime(): ApiRuntime {
  const ctx = useContext(ApiContext);
  if (ctx) return ctx;
  return { api: conversationApi, config: getRuntimeConfig() }; // đọc tại thời điểm gọi
}

export function ApiProvider({ value, children }: { value: ApiRuntime; children: React.ReactNode }) {
  // `value` do mount() dựng sẵn và giữ ổn định theo instance; memo để đổi identity không kéo theo
  // re-render vô cớ cả cây con.
  const stable = useMemo(() => value, [value]);
  return <ApiContext.Provider value={stable}>{children}</ApiContext.Provider>;
}

/** Bộ API của root hiện tại. Không có Provider → bộ mặc định (app chính). */
export function useApi(): ConversationApi {
  return useRuntime().api;
}

/** Config của root hiện tại — dùng cho thứ phụ thuộc apiBase (vd khoá localStorage, check CORS). */
export function useApiConfig(): RuntimeConfig {
  return useRuntime().config;
}

/** apiBase của root hiện tại có trỏ sang origin khác không (BE chưa có CORS → phải báo rõ). */
export function useIsCrossOrigin(): boolean {
  return isCrossOriginFor(useRuntime().config);
}
