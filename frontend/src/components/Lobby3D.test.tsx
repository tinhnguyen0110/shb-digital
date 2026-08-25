// Lobby3D.test.tsx — GPU-leak fix (architect 24/8): unit test cho `disposeSceneResources` — hàm
// thuần tách khỏi effect mount (renderer/WebGL không dựng được trong jsdom, nhưng
// Scene/Mesh/Geometry/Material/Texture của three.js thì dựng bình thường, không cần WebGL).
// Trước fix: cleanup chỉ gọi `renderer.dispose()` — bỏ sót geometry/material/texture, leak tích
// luỹ qua các lần mount (logout/login Landing, đổi tab Workspace) → main-thread nặng dần/treo.
import { describe, it, expect, vi, afterEach } from 'vitest';
import * as THREE from 'three';
import { render, act } from '@testing-library/react';
import { disposeSceneResources, readThemeColor, Lobby3D } from './Lobby3D';

describe('disposeSceneResources — GPU-leak fix', () => {
  it('dispose geometry của mọi Mesh trong scene', () => {
    const scene = new THREE.Scene();
    const geo = new THREE.BoxGeometry(1, 1, 1);
    const mat = new THREE.MeshBasicMaterial();
    const mesh = new THREE.Mesh(geo, mat);
    scene.add(mesh);

    const geoSpy = vi.spyOn(geo, 'dispose');
    disposeSceneResources(scene);
    expect(geoSpy).toHaveBeenCalledTimes(1);
  });

  it('dispose material của mọi Mesh (single material)', () => {
    const scene = new THREE.Scene();
    const mat = new THREE.MeshStandardMaterial();
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(1), mat));

    const matSpy = vi.spyOn(mat, 'dispose');
    disposeSceneResources(scene);
    expect(matSpy).toHaveBeenCalledTimes(1);
  });

  it('dispose CẢ MẢNG material khi mesh dùng nhiều material (multi-material mesh)', () => {
    const scene = new THREE.Scene();
    const mat1 = new THREE.MeshBasicMaterial();
    const mat2 = new THREE.MeshBasicMaterial();
    scene.add(new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), [mat1, mat2]));

    const spy1 = vi.spyOn(mat1, 'dispose');
    const spy2 = vi.spyOn(mat2, 'dispose');
    disposeSceneResources(scene);
    expect(spy1).toHaveBeenCalledTimes(1);
    expect(spy2).toHaveBeenCalledTimes(1);
  });

  it('dispose TEXTURE gắn trên material (vd map/emissiveMap) — không hardcode tên field', () => {
    const scene = new THREE.Scene();
    const tex = new THREE.Texture();
    const emissiveTex = new THREE.Texture();
    const mat = new THREE.MeshStandardMaterial({ map: tex, emissiveMap: emissiveTex });
    scene.add(new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat));

    const texSpy = vi.spyOn(tex, 'dispose');
    const emissiveSpy = vi.spyOn(emissiveTex, 'dispose');
    disposeSceneResources(scene);
    expect(texSpy).toHaveBeenCalledTimes(1);
    expect(emissiveSpy).toHaveBeenCalledTimes(1);
  });

  it('dispose texture của Sprite (SpriteMaterial.map) — nameLabel/numDisc/statusIcon trong Lobby3D dùng Sprite', () => {
    const scene = new THREE.Scene();
    const tex = new THREE.Texture();
    const spriteMat = new THREE.SpriteMaterial({ map: tex });
    scene.add(new THREE.Sprite(spriteMat));

    const texSpy = vi.spyOn(tex, 'dispose');
    const matSpy = vi.spyOn(spriteMat, 'dispose');
    disposeSceneResources(scene);
    expect(texSpy).toHaveBeenCalledTimes(1);
    expect(matSpy).toHaveBeenCalledTimes(1);
  });

  it('duyệt LỒNG NHAU (Group chứa nhiều Mesh) — khớp cấu trúc station()/person() thật trong Lobby3D', () => {
    const scene = new THREE.Scene();
    const group = new THREE.Group();
    const geoA = new THREE.BoxGeometry(1, 1, 1);
    const geoB = new THREE.SphereGeometry(1);
    group.add(new THREE.Mesh(geoA, new THREE.MeshBasicMaterial()));
    group.add(new THREE.Mesh(geoB, new THREE.MeshBasicMaterial()));
    scene.add(group);

    const spyA = vi.spyOn(geoA, 'dispose');
    const spyB = vi.spyOn(geoB, 'dispose');
    disposeSceneResources(scene);
    expect(spyA).toHaveBeenCalledTimes(1);
    expect(spyB).toHaveBeenCalledTimes(1);
  });

  it('object KHÔNG có geometry/material (vd Light, Group rỗng) → không throw', () => {
    const scene = new THREE.Scene();
    scene.add(new THREE.AmbientLight(0xffffff));
    scene.add(new THREE.Group());
    expect(() => disposeSceneResources(scene)).not.toThrow();
  });

  it('scene RỖNG → không throw', () => {
    const scene = new THREE.Scene();
    expect(() => disposeSceneResources(scene)).not.toThrow();
  });

  it('sau dispose, scene.children rỗng (scene.clear() đã chạy — không giữ tham chiếu object cũ)', () => {
    const scene = new THREE.Scene();
    scene.add(new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial()));
    disposeSceneResources(scene);
    expect(scene.children.length).toBe(0);
  });
});

// ── S28 T28-9: nền scene bám token theme ──────────────────────────────────────────────────────
// Chỉ test được HÀM ĐỌC TOKEN (jsdom không có WebGL nên scene không dựng). Đủ để khoá thứ dễ vỡ
// nhất: đọc hụt token thì PHẢI trả màu cũ, KHÔNG được trả chuỗi rỗng.
// (Đã kiểm bằng tay: `new THREE.Color('')` KHÔNG ném — nó cảnh báo rồi trả TRẮNG `ffffff`. Nên
// hậu quả của việc trả rỗng không phải crash mà là **nền trắng câm ở dark mode**, đúng cái bug
// T28-9 sinh ra để dẹp. Ghi rõ vì đoán "chắc nó ném" là cách bịa hành vi thư viện.)
describe('readThemeColor — nền lobby 3D theo theme (T28-9)', () => {
  it('đọc được biến → trả đúng giá trị (đã trim)', () => {
    const el = document.createElement('div');
    el.style.setProperty('--p1', ' #211f1d ');
    document.body.appendChild(el);
    expect(readThemeColor(el, '--p1', '#f4f7fc')).toBe('#211f1d');
    el.remove();
  });

  it('không có biến → trả FALLBACK (màu tô cứng cũ), không trả rỗng', () => {
    const el = document.createElement('div');
    document.body.appendChild(el);
    const got = readThemeColor(el, '--khong-ton-tai', '#f4f7fc');
    expect(got).toBe('#f4f7fc');
    // và giá trị đó phải ra ĐÚNG màu cũ khi đưa vào THREE — không phải một màu mặc định nào khác
    expect(new THREE.Color(got).getHexString()).toBe('f4f7fc');
    el.remove();
  });

  it('getComputedStyle ném → vẫn trả fallback, không để lỗi thoát ra ngoài', () => {
    const spy = vi.spyOn(window, 'getComputedStyle').mockImplementation(() => { throw new Error('no CSSOM'); });
    expect(readThemeColor(document.createElement('div'), '--p1', '#f4f7fc')).toBe('#f4f7fc');
    spy.mockRestore();
  });
});

// ── T28-9b: nhãn DOM `data-scene-bg` ───────────────────────────────────────────────────────────
// Đây là bằng chứng thay cho pixel: tester đọc attribute ở 2 theme thay vì `gl.readPixels()` (thứ
// trả "không đổi" cho CẢ đối chứng dương khi render đóng băng trong tab automation).
// Test chạy được trong jsdom vì nhãn cố tình nằm NGOÀI khối dựng WebGL.
describe('data-scene-bg — nhãn DOM cho nền 3D (T28-9b)', () => {
  const setToken = (hex: string | null) => {
    if (hex) document.documentElement.style.setProperty('--p1', hex);
    else document.documentElement.style.removeProperty('--p1');
  };
  afterEach(() => setToken(null));

  it('mount → có nhãn ngay, đúng màu token đang áp', () => {
    setToken('#ffffff');
    const { container } = render(<Lobby3D agents={{}} />);
    expect(container.querySelector('.lobby3d')).toHaveAttribute('data-scene-bg', '#ffffff');
  });

  it('đổi theme (token đổi + phát themechange) → nhãn ĐỔI theo', async () => {
    setToken('#ffffff');
    const { container } = render(<Lobby3D agents={{}} />);
    const el = container.querySelector('.lobby3d')!;
    expect(el).toHaveAttribute('data-scene-bg', '#ffffff');

    setToken('#211f1d'); // giả lập :root[data-theme='dark']
    // KHÔNG chờ nhịp nào: nhãn phải đổi ĐỒNG BỘ ngay trong handler. Đây là điều kiện SỐNG CÒN —
    // bản đầu bọc `requestAnimationFrame` và đo được là rAF KHÔNG CHẠY trong tab automation
    // (`visibilityState='hidden'`), đúng cái bệnh mà nhãn này sinh ra để chữa. Test await 20ms
    // sẽ PASS cho cả bản hỏng đó, nên ở đây cố tình assert NGAY, không cho nợ một frame nào.
    act(() => { window.dispatchEvent(new Event('themechange')); });
    expect(el).toHaveAttribute('data-scene-bg', '#211f1d');
  });

  it('không đọc được token → nhãn về ĐÚNG màu fallback cũ, không rỗng/không đen', () => {
    setToken(null);
    const { container } = render(<Lobby3D agents={{}} />);
    // #f4f7fc = màu tô cứng trước T28-9; nhãn phải nói thật thứ đang áp, kể cả khi là fallback
    expect(container.querySelector('.lobby3d')).toHaveAttribute('data-scene-bg', '#f4f7fc');
  });
});
