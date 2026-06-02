# Pump 3D Viewer / 显微镜 3D 元件交互标注

> **状态：KS1 BBOX 预览完成，STL mesh 已导出，待替换**  
> 目录：`work/pump-3d-viewer`  
> 开始：2025-06-02

## 最终目标

一个网页前端，展示 3D 显微镜模型（理想情况是组合好的多零件装配体），用户可以：
- 旋转/缩放/平移模型
- 点击零件查看名称和说明
- 爆炸视图（分解动画）
- 只标注用户关心的几个大元素（非全部零件）

## 核心发现：Thorlabs 不提供装配体 CAD

### Thorlabs CAD 模型的真实情况

**已下载验证了 3 个产品**（OT1 物镜转台、KS1 位移台、KM100 镜架）：

| 产品 | 类型 | STEP | 装配层级 | Solid Body数 |
|------|------|------|---------|-------------|
| OT1 | 物镜转台 | 891KB | ❌ 单零件 | 4个 |
| KS1 | 位移台 | 7.5MB | ❌ 单零件 | 34个 |
| KM100 | 镜架 | 3.4MB | ❌ 单零件 | 17个 |

**关键结论**：
1. Thorlabs 所有 CAD 都是**单个零件**，`NEXT_ASSEMBLY_USAGE_OCCURRENCE=0`
2. Thorlabs 只卖零部件不卖整机，所以 CAD 文件天生是单件 — 没有"由多个子零件组成的显微镜"
3. 每个 STEP 文件内部有若干无名 solid body（实体），但这些 body 没有有意义的名称，只是纯几何

**对项目的影响**：
- 原来设想的"下载一个显微镜装配体→拆零件→标注"这条路走不通
- 需要换策略：多零件拼合 / Solid Body 拆分 / 开源显微镜 三选一

## 当前进度

### 已完成
- [x] 离心泵 programmatic 3D 模型 + 交互（`index.html`）
- [x] 桃子解剖 PBR 模型 + 交互（`peach.html`）
- [x] Three.js 零件选择/高亮/爆炸视图 pipeline 验证通过
- [x] Thorlabs KS1 STEP 下载并解析：34 个 solid body，按图纸分 7 组
- [x] BBOX 占位渲染（`ks1_viewer.html`）：旋转/缩放/点选/爆炸/透视 ✅
- [x] FreeCAD headless 导出 30 个真实 STL mesh（`ks1_bodies/`）

### 待解决
- [ ] 用 STLLoader 替换 BBOX geometry
- [ ] 从图纸补充零件名称/描述
- [ ] 响应式移动端适配

## 三条可能路线

### 路线 A：多零件拼合（推荐先试）
下载几个相关的 Thorlabs 产品（物镜 + 转台 + 镜筒 + 载物台），分别转 glTF，在 Three.js 中拼成一个显微镜。每个零件天然有产品名。

- ✅ 每个零件有 Thorlabs 产品名，标注自动完成
- ❌ 需要手动调整零件位置和装配关系
- ❌ 视觉效果取决于零件选择的合理性

### 路线 B：单零件 Solid Body 拆分
用 OCCT/PythonOCC 读取单零件 STEP，把内部的多个 `MANIFOLD_SOLID_BREP` 拆成独立 mesh 导出。KS1 有 34 个 body 可以当"零件"用。

- ✅ 一步下载，拆解自动化
- ❌ 每个 body 没有名称（`Solid1`, `Solid2`...），需要人工命名
- ❌ 需要 OCCT 编译或 pythonOCC 环境

### 路线 C：OpenFlexure 开源显微镜
[OpenFlexure](https://openflexure.org/) 是开源 3D 打印显微镜，有完整的装配体 CAD。

- ✅ 真正的多零件装配体
- ✅ 零件有名称
- ❌ 不是 Thorlabs 商业产品的外观
- ❌ 主要是 3D 打印件，外观不如 Thorlabs 精致

## 实际采用方案：路线 B（Solid Body 拆分）

KS1 有 34 个 solid body，用 Python 解析 STEP 提取 bbox → 按图纸分组 → Three.js BBOX 预览 → FreeCAD 导出真实 STL。

## 项目文件结构

```
pump-3d-viewer/
├── index.html           # 离心泵 3D 教学模型
├── peach.html           # 桃子解剖模型
├── ks1_viewer.html      # KS1 精密运动镜架 3D 交互
├── ks1_body_map.json    # Body 尺寸/坐标/分组数据
├── cad_models/
│   ├── KS1-Step.step    # Thorlabs 原始 STEP (7.5MB, 34 bodies)
│   └── KS1-drawing.png  # 工程图纸截图
├── ks1_bodies/          # FreeCAD 导出的 30 个 STL mesh
│   └── body_000~029.stl
├── README.md
└── FAILURES.md
```

## 技术方案调查

### STEP → glTF 转换工具

| 工具 | ⭐ | 语言 | 零件层级保留 | 备注 |
|------|-----|------|-------------|------|
| [wangerzi/3d-model-convert-to-gltf](https://github.com/wangerzi/3d-model-convert-to-gltf) | 308 | JS/C++ | ❌ 已知bug缺失 | 功能最全但明确标注 "stp→gltf missing node" |
| [s1mb1o/step2gltf](https://github.com/s1mb1o/step2gltf) | 11 | C++ (OCCT) | ✅ 截图显示保留 | 基于 OpenCascade 原生 glTF writer，需要编译 OCCT |
| [vxmdesign/stp2gltf](https://github.com/vxmdesign/stp2gltf) | 27 | JS | 不确定 | Web端工具 |
| [xslasd/step2glb](https://github.com/xslasd/step2glb) | 32 | Go | 不确定 | 多格式支持 |

### OCCT (OpenCascade) 相关

- **`RWGltf_CafWriter`**（OCCT 7.5+）：原生支持带装配层级的 glTF 导出
- **`andymai/occt-wasm`**（9⭐）：OCCT 编译为 WebAssembly，可在浏览器端做 STEP 解析
- **pythonOCC** / **CadQuery**：Python 绑定的 OCCT，可脚本化处理 STEP 装配体

### 零件标注方案

**理想流程**：
```
Thorlabs STEP → (OCCT) → glTF 保留零件名 → Three.js 加载 → 自动生成标注
```

**现实问题**：
1. STEP 文件内零件名可能是 `Part_001`, `Part_002` 这种无意义名称
2. 需要手动建立 `Part_001 → "物镜"` 的映射表
3. 如果转换丢失了层级，所有零件合并成一个 mesh，那就需要先在 CAD 工具里拆

**可能路线**：
1. **Blender + python 脚本**：导入 STEP → 手动/半自动分组零件 → 导出 glTF
2. **FreeCAD 脚本**：用 FreeCAD Python API 读取装配体结构，按零部件名导出独立 STL/glTF
3. **Thorlabs 单零件下载**：如果 Thorlabs 支持逐个零件下载，绕过拆解问题

## 运行方式

```bash
cd pump-3d-viewer
python3 -m http.server 8765
# 浏览器打开 http://localhost:8765/ks1_viewer.html
```

> ⚠️ 不能直接 `file://` 打开 — fetch JSON 会被 CORS 拦截。

## 下一步

1. 用 Three.js STLLoader 替换 BBOX geometry
2. 从 KS1 图纸补充零件名和描述
3. 移动端响应式适配
