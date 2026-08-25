// api/index.ts — cổng duy nhất app dùng để nói chuyện với "backend". Cờ VITE_USE_MOCK_API chọn
// mock hay REST thật — env TƯỜNG MINH luôn thắng ('true'/'false', 2 chiều); KHÔNG set (rỗng/
// undefined) → quyết theo MODE: `test` dùng mock (336 test giữ nguyên, không cần spy mọi
// method), `development`/`production` bắn API THẬT (T22-4 — trước đây mock là mặc định của
// MỌI mode kể cả `npm run dev` trần, đúng bẫy đã ăn cả team-lead lẫn architect, D-74).
// Giá trị lạ không phải đúng-literal 'true'/'false' (vd 'TRUE'/'1'/rác) → coi như false (KHÔNG
// văng, KHÔNG rơi về nhánh MODE — người đã set gì đó thì tôn trọng ý "không phải true" của họ).
// Đặt VITE_USE_MOCK_API=true trong .env (hoặc export trước khi `npm run dev`) để bật mock dev;
// =false trước `npm run test` để test bắn API thật (đường cho e2e sau này).
// Mọi report/log PHẢI khai trạng thái cờ này (CLAUDE.md nghề FE — mock sau CỜ ENV tắt-được).

import { createApiClient, ApiRequestError } from './client';
import { createMockEventSource, mockBackend, type MinimalEventSource } from './mock';
import { mockGetAgentSurface, mockGetAuditStory, mockGetShadowAgreement, mockGetCustomerGuarantees } from './mockData';
import { apiUrlFor, getRuntimeConfig, type RuntimeConfig } from './runtimeConfig';
import { fetchEventSource } from './sseFetch';
import type { AgentSurface, CustomerGuaranteesResponse, ApprovalRow, Assessment, AuditRow, AuditStory, AuthUser, CompareResult, Conversation, ConversationFullState, CostResponse, CostTrendResponse, FormSubmitResult, LoginResult, ModelsResponse, NotificationItem, ShadowAgreementResponse, StatsResponse, StatsWindow } from '../types';

// True when the app talks to the in-memory mock backend instead of the real REST API.
const rawMockFlag = import.meta.env.VITE_USE_MOCK_API;
export const USE_MOCK_API =
  rawMockFlag != null && rawMockFlag !== ''
    ? rawMockFlag === 'true'
    : import.meta.env.MODE === 'test';

// Backend surface the app depends on — one implementation for mock, one for real REST.
export interface ConversationApi {
  login(username: string, password: string): Promise<LoginResult>;
  register(username: string, password: string, email?: string): Promise<LoginResult>;
  otpRequest(email: string): Promise<{ ok: true }>; // S19 T19-3 — cửa OTP khách
  otpVerify(email: string, code: string): Promise<LoginResult>;
  logout(): Promise<void>;
  me(): Promise<{ user: AuthUser }>;
  getAuthProviders(): Promise<{ password: boolean; google: boolean }>;
  listConversations(): Promise<Conversation[]>;
  createConversation(title: string, provider?: string, model?: string, surface?: 'full' | 'embed'): Promise<Conversation>;
  updateConversation(id: string, patch: { title?: string; provider?: string; model?: string }): Promise<Conversation>;
  deleteConversation(id: string): Promise<void>;
  getConversation(id: string): Promise<ConversationFullState>;
  sendChat(id: string, content: string): Promise<void>;
  decideApproval(id: string, decision: 'approved' | 'rejected', reason: string): Promise<unknown>;
  auditByConv(convId: string): Promise<AuditRow[]>;
  auditByTask(taskId: string): Promise<AuditRow[]>;
  interruptTask(convId: string, taskId: string): Promise<unknown>;
  // Control Tower (T4-6)
  listApprovals(status?: string): Promise<ApprovalRow[]>;
  auditFiltered(filters?: Record<string, string>): Promise<AuditRow[]>;
  getModels(): Promise<ModelsResponse>;
  runCompare(question: string): Promise<CompareResult>;
  // Admin stats + assessments (S13) + cost dashboard (S16 T16-3)
  getStats(window?: StatsWindow): Promise<StatsResponse>;
  getCost(window?: StatsWindow): Promise<CostResponse>;
  getCostTrend(window: StatsWindow, bucket: 'hour' | 'day', groupBy: 'model' | 'role'): Promise<CostTrendResponse>;
  listAssessments(owner?: string, limit?: number): Promise<Assessment[]>;
  // Form intake + bell (T9-3)
  submitForm(convId: string, cardId: string, values: Record<string, string>): Promise<FormSubmitResult>;
  getNotifications(): Promise<NotificationItem[]>;
  // Agent surface — tờ khai quyền dẫn xuất từ code (S23 T23-1a). Chung 1 endpoint cho bảng admin
  // đầy đủ (Control Tower) lẫn bản gọn khách (chỉ đọc guarantees[].claim_vi).
  getAgentSurface(): Promise<AgentSurface>;
  // Audit story — kể lại câu chuyện 1 hồ sơ/biên nhận cho thanh tra/hậu kiểm (S23 T23-9).
  getAuditStory(key: string): Promise<AuditStory>;
  // Sổ đối chiếu bóng (S26 T26-2) — admin.
  getShadowAgreement(): Promise<ShadowAgreementResponse>;
  // Bản gọn cho khách (S28 T28-6) — endpoint riêng, khách gọi được.
  getCustomerGuarantees(): Promise<CustomerGuaranteesResponse>;
  openEventSource(convId: string): MinimalEventSource;
}

// In-memory mock implementation of the backend surface (used when USE_MOCK_API is true).
const mockApi: ConversationApi = {
  async login(username: string) {
    // mock không auth — chấp nhận mọi credential, trả role theo username (admin→admin, còn lại user).
    return { token: 'mock-token', user: { username, role: username === 'admin' ? 'admin' as const : 'user' as const } };
  },
  async register(username: string) {
    // mock đăng ký: khách MỚI → role customer + owner_id giả (như /register thật auto-login).
    return { token: 'mock-token', user: { username, role: 'customer' as const, owner_id: null } };
  },
  // mock OTP (S19 T19-3): request luôn {ok:true} (đúng contract, không phân biệt email tồn tại
  // hay không — chống enumeration ngay cả ở mock, tránh dev quen sai thói FE). verify: code cố
  // định '111111' (khớp account ghim `tester@example.test`) → thành công; sai → 401 otp_invalid,
  // MỘT message chung (y hệt server thật collapse mọi lý do — mock không tiết lộ khác BE thật).
  async otpRequest() {
    return { ok: true as const };
  },
  async otpVerify(email: string, code: string) {
    if (code !== '111111') {
      throw new ApiRequestError(401, { code: 'otp_invalid', message: 'Mã không đúng hoặc đã hết hạn.', hint: 'Kiểm tra lại mã hoặc yêu cầu gửi mã mới.', retryable: true }, 'otp_invalid');
    }
    return { token: 'mock-otp-token', user: { username: email, role: 'customer' as const, owner_id: null } };
  },
  async logout() {
    // mock: no-op (mock không có cookie thật). App set anon sau đó.
  },
  async me() {
    // mock: luôn "chưa login" → App hiện Login (mock mode dùng để test luồng Login). Mock không
    // có DEV_SKIP_AUTH. Ném 401-shape để App bắt như /me thật khi flag OFF.
    throw new ApiRequestError(401, { code: 'unauthorized', message: 'mock: chưa đăng nhập', hint: 'đăng nhập', retryable: false }, 'unauthorized');
  },
  async getAuthProviders() {
    // mock: chỉ password (Google là cửa server thật — mock không mô phỏng OAuth redirect).
    return { password: true, google: false };
  },
  async listConversations() {
    return mockBackend.listConversations();
  },
  async createConversation(title: string, provider?: string, model?: string, surface?: 'full' | 'embed') {
    return mockBackend.createConversation(title, provider, model, surface);
  },
  async updateConversation(id: string, patch: { title?: string; provider?: string; model?: string }) {
    return mockBackend.updateConversation(id, patch);
  },
  async deleteConversation(id: string) {
    await mockBackend.deleteConversation(id);
  },
  async getConversation(id: string) {
    return mockBackend.getFullState(id);
  },
  async sendChat(id: string, content: string) {
    await mockBackend.sendChat(id, content);
  },
  async decideApproval(id: string, decision: 'approved' | 'rejected', reason: string) {
    await mockBackend.decideApproval(id, decision, reason);
  },
  async auditByConv(convId: string) {
    return mockBackend.auditByConv(convId);
  },
  async auditByTask(taskId: string) {
    return mockBackend.auditByTask(taskId);
  },
  async interruptTask(convId: string, taskId: string) {
    return mockBackend.interruptTask(convId, taskId);
  },
  async listApprovals(status = 'pending') {
    return mockBackend.listApprovals(status);
  },
  async auditFiltered(filters: Record<string, string> = {}) {
    return mockBackend.auditFiltered(filters);
  },
  async getModels() {
    return mockBackend.getModels();
  },
  async runCompare(question: string) {
    return mockBackend.runCompare(question);
  },
  async getStats(window: StatsWindow = '24h') {
    return mockBackend.getStats(window);
  },
  async getCost(window: StatsWindow = '24h') {
    return mockBackend.getCost(window);
  },
  async getCostTrend(window: StatsWindow, bucket: 'hour' | 'day', groupBy: 'model' | 'role') {
    return mockBackend.getCostTrend(window, bucket, groupBy);
  },
  async listAssessments(owner?: string, limit?: number) {
    return mockBackend.listAssessments(owner, limit);
  },
  async submitForm(convId: string, cardId: string, values: Record<string, string>) {
    return mockBackend.submitForm(convId, cardId, values);
  },
  async getNotifications() {
    return mockBackend.getNotifications();
  },
  async getAgentSurface() {
    return mockGetAgentSurface();
  },
  async getAuditStory(key: string) {
    return mockGetAuditStory(key);
  },
  async getShadowAgreement() {
    return mockGetShadowAgreement();
  },
  async getCustomerGuarantees() {
    return mockGetCustomerGuarantees();
  },
  openEventSource(convId: string) {
    return createMockEventSource(convId);
  },
};

// Open the real SSE stream and adapt DOM EventSource to the MinimalEventSource shape.
// wrap DOM EventSource → MinimalEventSource (bỏ event-arg, chỉ chuyển .data + tín hiệu open/error).
function browserEventSourceWith(cfg: RuntimeConfig, convId: string): MinimalEventSource {
  // S24 T24-4: có token (widget nhúng) → PHẢI đi fetch-stream, vì EventSource không set được
  // header Authorization. Không token (app thường) → EventSource + cookie y như cũ, không đổi.
  if (cfg.token) return fetchEventSource(convId, cfg);
  const src = new EventSource(apiUrlFor(cfg, `/api/conversations/${convId}/sse`), { withCredentials: true });
  const es: MinimalEventSource = {
    onopen: null,
    onmessage: null,
    onerror: null,
    close: () => src.close(),
  };
  src.onopen = () => es.onopen?.();
  // heartbeat backend = DATA-frame `data:{"type":"ping",...}` (event MẶC ĐỊNH, không named) → vào
  // onmessage như mọi event khác. Hook parse type==='ping' → reset watchdog + bỏ qua render. D-54.
  src.onmessage = (ev: MessageEvent) => es.onmessage?.({ data: String(ev.data) });
  src.onerror = () => es.onerror?.();
  return es;
}

// S27 T27-2: dựng bộ API REST gắn với MỘT config (per-root). `conversationApi` mặc định vẫn là
// bản đọc-global → app chính + mọi test cũ không đổi một ly.
function createRealApi(getCfg: () => RuntimeConfig): ConversationApi {
  const c = createApiClient(getCfg);
  return {
    login: c.login,
    register: c.register,
    otpRequest: c.otpRequest,
    otpVerify: c.otpVerify,
    logout: c.logout,
    me: c.me,
    getAuthProviders: c.getAuthProviders,
    listConversations: c.listConversations,
    createConversation: c.createConversation,
    updateConversation: c.updateConversation,
    deleteConversation: c.deleteConversation,
    getConversation: c.getConversation,
    sendChat: c.sendChat,
    decideApproval: c.decideApproval,
    auditByConv: c.auditByConv,
    auditByTask: c.auditByTask,
    interruptTask: c.interruptTask,
    listApprovals: c.listApprovals,
    auditFiltered: c.auditFiltered,
    getModels: c.getModels,
    runCompare: c.runCompare,
    getStats: c.getStats,
    getCost: c.getCost,
    getCostTrend: c.getCostTrend,
    listAssessments: c.listAssessments,
    submitForm: c.submitForm,
    getNotifications: c.getNotifications,
    getAgentSurface: c.getAgentSurface,
    getAuditStory: c.getAuditStory,
    getShadowAgreement: c.getShadowAgreement,
    getCustomerGuarantees: c.getCustomerGuarantees,
    openEventSource: (convId: string) => browserEventSourceWith(getCfg(), convId),
  };
}

/** Bộ API mặc định (đọc runtimeConfig toàn cục) — app chính dùng cái này, y như trước. */
const realApi: ConversationApi = createRealApi(getRuntimeConfig);

/** S27 T27-2: dựng bộ API cho MỘT instance nhúng, mang config riêng của nó.
 *  Mock mode vẫn dùng chung mockBackend (mock không có khái niệm apiBase/token). */
export function createConversationApi(getCfg: () => RuntimeConfig): ConversationApi {
  return USE_MOCK_API ? mockApi : createRealApi(getCfg);
}


// The single backend gateway the app imports — mock or real depending on the env flag.
export const conversationApi: ConversationApi = USE_MOCK_API ? mockApi : realApi;
