// Lobby3D.test.tsx — GPU-leak fix (architect 24/8): unit test cho `disposeSceneResources` — hàm
// thuần tách khỏi effect mount (renderer/WebGL không dựng được trong jsdom, nhưng
// Scene/Mesh/Geometry/Material/Texture của three.js thì dựng bình thường, không cần WebGL).
// Trước fix: cleanup chỉ gọi `renderer.dispose()` — bỏ sót geometry/material/texture, leak tích
// luỹ qua các lần mount (logout/login Landing, đổi tab Workspace) → main-thread nặng dần/treo.
import { describe, it, expect, vi } from 'vitest';
import * as THREE from 'three';
import { disposeSceneResources } from './Lobby3D';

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
