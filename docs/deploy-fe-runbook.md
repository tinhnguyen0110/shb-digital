# Runbook deploy FE ít-downtime + rollback nhanh (19/7 — mode rsync, git push khoá)

> Nguyên tắc: phần LÂU (build image) chạy trong khi bản cũ vẫn phục vụ → downtime chỉ còn
> cú swap container (~2–5s). Rollback KHÔNG rebuild — đổi tag image đã lưu → ~5s về bản cũ.
> DB/backend không đụng (`--no-deps`). Cloudflare không cần purge (index.html no-cache +
> assets hash immutable — §4b deploy.md).

## Phase 0 — CHỐT ĐIỂM QUAY VỀ (trước khi rsync, 1 phút)
```bash
# trên VM
cd ~/shb-digital
# 1. Ghi lại hash bundle đang chạy (bằng chứng trạng thái cũ)
curl -s https://digital.tinhdev.com/ | grep -o 'assets/index-[^"]*' | tee /tmp/fe_hash_before
# 2. Tag image FE đang chạy làm điểm rollback (KHÔNG đụng container)
IMG=$(docker compose -f docker-compose.prod.yml images frontend --format '{{.Repository}}:{{.Tag}}' | head -1)
docker tag "$IMG" shb-frontend:rollback-$(date +%d%m)   # vd shb-frontend:rollback-1907
docker image ls | grep shb-frontend                      # xác nhận tag tồn tại
```

## Phase 1 — RSYNC + BUILD (bản cũ vẫn phục vụ — 0 downtime, ~1–3 phút)
```bash
# từ máy local (repo root) — CHỈ source FE, exclude rác
rsync -az --delete \
  --exclude node_modules --exclude dist --exclude .vite \
  frontend/ dev-vm:~/shb-digital/frontend/
# trên VM: build image MỚI, container cũ vẫn chạy
cd ~/shb-digital && docker compose -f docker-compose.prod.yml build frontend
```

## Phase 1b — CANARY (kiểm image mới TRƯỚC khi swap, ~30s, 0 downtime)
```bash
NEWIMG=$(docker compose -f docker-compose.prod.yml images frontend -q >/dev/null; \
         docker images --format '{{.Repository}}:{{.Tag}}' | grep -v rollback | grep shb | head -1)
# đơn giản hơn: compose build vừa xong → image tên compose mặc định; chạy thử cổng phụ 127.0.0.1
docker run -d --rm --name fe_canary -p 127.0.0.1:3012:80 $(docker compose -f docker-compose.prod.yml config --images | grep -i front || echo shb-digital-frontend)
curl -fsS http://127.0.0.1:3012/ | grep -o 'assets/index-[^"]*'   # index mới trả hash MỚI
curl -fsS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:3012/$(curl -fsS http://127.0.0.1:3012/ | grep -o 'assets/index-[^"]*\.js' | head -1)  # bundle 200
docker stop fe_canary
# canary FAIL → DỪNG — bản cũ chưa hề bị đụng, sửa rồi build lại.
```

## Phase 1c — STAGING CHO NGƯỜI TEST (sếp chốt 19/7: deploy host phụ → sếp test OK → mới swap)
```bash
# trên VM — chạy image MỚI ở container phụ, CÙNG network prod (FE proxy /api → backend thật, data thật)
NET=$(docker network ls --format '{{.Name}}' | grep shb132 | head -1)
docker run -d --rm --name fe_staging --network "$NET" -p 127.0.0.1:3012:80 <image-mới-vừa-build>
curl -fsS http://127.0.0.1:3012/ >/dev/null && echo STAGING_UP
# mở ra ngoài bằng QUICK TUNNEL (không đụng cloudflared systemd/ingress prod — zero rủi ro one-way)
nohup cloudflared tunnel --url http://localhost:3012 > /tmp/fe_staging_tunnel.log 2>&1 &
sleep 5 && grep -o 'https://[a-z0-9-]*\.trycloudflare\.com' /tmp/fe_staging_tunnel.log | head -1
# → gửi URL này cho sếp test. Lưu ý: URL công khai-ngẫu-nhiên, trỏ vào backend THẬT — dùng xong tắt ngay.
```
Sếp test OK → Phase 2 swap. Sếp bắt lỗi → sửa → build lại → thay container staging, prod chưa hề đụng.
```bash
# dọn staging sau khi xong (bắt buộc):
docker stop fe_staging; pkill -f "tunnel --url http://localhost:3012"
```

## Phase 2 — SWAP (cửa sổ downtime duy nhất: ~2–5s)
```bash
docker compose -f docker-compose.prod.yml up -d --no-deps frontend
```

## Phase 3 — VERIFY 60 giây (§4b + smoke)
```bash
curl -sI https://digital.tinhdev.com/ | grep -i cache-control       # PHẢI no-cache
curl -s  https://digital.tinhdev.com/ | grep -o 'assets/index-[^"]*' # hash PHẢI ≠ /tmp/fe_hash_before
# mắt thường: landing (số mới) → login c001 → chip hiện → 1 turn chạy (spinner + bubble 3D) → admin Tower mở
```

## ROLLBACK (khi bản mới lỗi — ~5s, không rebuild)
```bash
cd ~/shb-digital
CUR=$(docker compose -f docker-compose.prod.yml config --images | grep -i front || echo shb-digital-frontend)
docker tag shb-frontend:rollback-1907 "$CUR"       # đè tag compose bằng image cũ
docker compose -f docker-compose.prod.yml up -d --no-deps frontend
curl -s https://digital.tinhdev.com/ | grep -o 'assets/index-[^"]*'  # PHẢI = /tmp/fe_hash_before
```
Lưu ý rollback: sau đó muốn deploy lại bản mới thì `build` lại (tag compose đã bị đè).

## Biên an toàn
- KHÔNG `--build` gộp trong `up` (buộc build xong mới swap — tách phase 1/2 như trên).
- KHÔNG đụng backend/db/cloudflared trong toàn bộ flow (`--no-deps`).
- Backend giữ nguyên → API contract cũ; FE mới chỉ thêm UI (chips/bubbles/badge) — không đổi call nào breaking (đã review).
- Nếu swap xong thấy lỗi TRẮNG TRANG do cache browser máy demo: hard-refresh 1 phát (index no-cache tự lo từ đó — §4b).
