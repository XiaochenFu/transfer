# FAILURES.md — 踩坑记录

> 每次试错后立即记录，不要记脑子里。

---

## #1 — 2025-06-02: GitHub 搜索第一次调查

**尝试路径**：在 GitHub 搜索 "STEP assembly split individual parts python opensource"
**结果**：相关开源工具极少。CAD 装配体拆分不是一个活跃的开源领域。

**发现**：
- `wangerzi/3d-model-convert-to-gltf`（308⭐）是唯一成规模的 STEP→glTF 转换器，但它明确列出已知 bug：**"stp/iges convert to gltf missing node"** — 转换过程中装配体层级/零件名丢失
- `s1mb1o/step2gltf`（11⭐）理论上能保留层级（基于 OCCT 原生 `RWGltf_CafWriter`），但需编译 C++ OpenCascade（依赖重，Ubuntu 22.04+ 才自带 7.5+）
- 没有找到专门做 "STEP 装配体 → 逐个零件导出 + Web 交互" 的开源项目

**结论**：没有开箱即用的方案。需要自己搭 pipeline。

---

## #2 — 核心矛盾确认

**问题**：
```
Thorlabs STEP 装配体（几十个零件） 
    → 转成 glTF 
    → 零件层级丢失 
    → 浏览器里是一个大 mesh 
    → 无法单独点选标注
```

**根本原因**：大多数 STEP→glTF 转换器把整个装配体三角化为一个 mesh，丢弃了 OCCT 里的 `TDF_Label` 装配树。

**OCCT 的能力 vs 实际可用性**：
- OCCT C++ API 有个 `RWGltf_CafWriter` 可以写出带 scene graph 的 glTF
- 但 OCCT 编译巨麻烦（~2小时），且没有预编译的 CLI 工具直接可用
- pythonOCC 理论上可以，但目前主流的 pythonOCC 封装不包含 glTF writer

---

## #3 — Thorlabs 模型本身的不确定性

**待验证**：
1. Thorlabs 的 STEP 文件里零件是否有有意义的名称？（还是 Part_001~Part_999）
2. 是否支持单零件逐一下载？
3. 不同产品线的模型质量和层级结构是否一致？

**风险**：如果 Thorlabs STEP 里零件名是无意义的序号，那么即使成功保留了装配层级，仍需要手动建立映射表。这个步骤无法完全自动化。

---

## #4 — Blender 路线（备用）

如果 OCCT 路线太麻烦，可以考虑：
1. Blender 导入 STEP（需要安装 FreeCAD/OCCT 插件）
2. 手动在 Blender 里分组 → 命名 → 导出 glTF
3. Three.js 加载

**但用户说了**：手动标注转换很麻烦。所以这条路作为最后的兜底方案，优先尝试自动化方案。

---

## #5 — occt-wasm（浏览器端方案）

`andymai/occt-wasm` 把 OCCT 编译成了 WebAssembly（~4MB brotli），在浏览器端就能解析 STEP 文件。

**优势**：不需要服务端，全在浏览器完成
**风险**：
- 9⭐ 的项目，成熟度未知
- 需要自己写提取零件层级的逻辑
- 三角化质量可能不如桌面端 OCCT

**优先级**：低于 pythonOCC 方案，但值得关注。如果能在浏览器端直接读取 STEP 并遍历装配体，那整个 pipeline 可以简化到纯前端。

---

## 经验教训

1. **CAD 领域开源工具贫瘠** — 大部分可用工具是 C++，Python 封装不全
2. **STEP→glTF 转换清一色丢层级** — 这是通用问题，非个别工具 bug
3. **OCCT 是唯一能完整保留装配层级的选择** — 但投入成本高
4. **先下载一个实际 Thorlabs 模型验证，不要假设格式**

---

## #6 — 2025-06-02: Thorlabs 实际下载验证

**尝试路径**：用 Puppeteer 爬 Thorlabs 产品页面，下载 OT1（物镜转台）、KS1（位移台）、KM100 的 CAD 包。

**结果**：
- Thorlabs 每个产品页面上"Support Documents"区域有 CAD 下载按钮（CAD PDF / DXF / SolidWorks / Step / eDrawing）
- 点击"Download All"下载 zip 包，内含全部格式
- 下载成功，但 **所有 STEP 文件都是单零件模型，不是装配体**

**具体数据**：

| 产品 | STEP大小 | PRODUCT | ASSEMBLY层级 | 实体数 |
|------|----------|---------|-------------|--------|
| OT1 物镜转台 | 891KB | `16231-E0W` | ❌ 无 | 4个 |
| KS1 位移台 | 7.5MB | `1579-E0W` | ❌ 无 | 34个 |
| KM100 镜架 | 3.4MB | `6628-E0W` | ❌ 无 | 17个 |

**致命发现**：所有 Thorlabs CAD 模型都是 `NEXT_ASSEMBLY_USAGE_OCCURRENCE=0`，即 **Thorlabs 不提供装配体 CAD 文件**。每个产品导出的 STEP 都是单个 PRODUCT，包含若干无名 solid body（MANIFOLD_SOLID_BREP）。

**影响**：用户想要的"组合好的 3D 元件"不可能直接从 Thorlabs 下载获得。Thorlabs 只卖零部件，不卖整机，所以 CAD 文件天然是单件。

**新策略选项**：
1. 自己组合多个 Thorlabs 零件（下载物镜+转台+载物台→手工拼合）
2. 用 OpenFlexure 开源显微镜（真正多零件装配体）
3. 利用单零件内部的 solid body 做"伪装配体"拆分（34个body可以当零件用，但没有名字）

---

## #7 — 2025-06-02: Thorlabs 网站爬取技术要点

**成功方法**：Puppeteer headless browser
```js
await page.goto('https://www.thorlabs.com/thorproduct.cfm?partnumber=XXXX');
// Wait for Vue SPA to render, then click "Download All" button
```

**失败方法**：
- `curl` + 任何 headers → 只返回 SPA shell（空 `<div id="app">`）❌
- Thorlabs REST API (`/api/*`) → 全部返回 SPA HTML ❌
- Thorlabs GraphQL (`/graphql`) → 需要认证，未登录用户看不到 schema ❌
- Wayback Machine → 只捕获了 SPA shell ❌
- `pip install playwright` → 没有 pip ❌

**唯一可行方案**：Puppeteer（npm 可用）+ headless Chromium ✅

---

## #8 — 2025-06-02: BBOX 预览方案验证成功 ✅

**尝试路径**：STEP → 解析 body 尺寸/坐标 → BBOX 占位渲染 → 验证分组正确性 → 再导出真实 mesh

**结果**：完全可行。

**流程**：
1. Python 解析 STEP 的 `MANIFOLD_SOLID_BREP` → 提取每个 body 的 bbox size + center
2. 按图纸手动分为 7 组（主体底座、调节旋钮、调节螺杆、锁定螺丝、预紧螺丝、固定螺丝、垫圈/弹簧）
3. Three.js BBOX 渲染（`ks1_viewer.html`）→ 旋转/缩放/点选/爆炸/透视全部正常
4. FreeCAD headless 导出 30 个真实 STL mesh（`ks1_bodies/body_000~029.stl`）

**关键经验**：
- BBOX 预览比直接上 STL 快得多，先验证分组和相机位置再换 mesh
- FreeCAD AppImage 可以 headless 批量导出 body STL，不需要 GUI
- JSON fetch 必须走 HTTP（`python3 -m http.server`），`file://` 协议 CORS 拦截

**结论**：BBOX 验证 → STL 替换 是最快路径。ks1_viewer.html 已经能跑，下一步用 STLLoader 替换 BoxGeometry。
