# Pump 3D Viewer / 显微镜 3D 元件交互标注

> **状态：CM502 显微镜 BBOX 预览完成（100/607 shells），KS1 完整 pipeline 跑通**  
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

**已下载验证了 4 个产品**：

| 产品 | 类型 | STEP | 实体类型 | Shell/Body | 格式 |
|------|------|------|---------|-----------|------|
| KS1 | 位移台 | 7.5MB | MANIFOLD_SOLID_BREP | 34 body | 实体 |
| OT1 | 物镜转台 | 891KB | MANIFOLD_SOLID_BREP | 4 body | 实体 |
| CM502 | 显微镜 | 97MB | OPEN_SHELL | 607 shell | **曲面** |
| MLJ050 | 升降台 | 8.6MB | OPEN_SHELL | 89 shell | **曲面** |

**关键结论**：
1. Thorlabs CAD 都是**单零件**，`NEXT_ASSEMBLY_USAGE_OCCURRENCE=0`
2. **两种 STEP 格式**：实体模型（MANIFOLD_SOLID_BREP）和曲面模型（OPEN_SHELL），需要不同处理 pipeline
3. 实体模型用纯 Python 解析即可，曲面模型必须用 FreeCAD

**对项目的影响**：
- 原来设想的"下载一个显微镜装配体→拆零件→标注"这条路走不通
- 需要换策略：多零件拼合 / Solid Body 拆分 / 开源显微镜 三选一

## 当前进度

### 已完成
- [x] 离心泵 programmatic 3D 模型 + 交互（`index.html`）
- [x] 桃子解剖 PBR 模型 + 交互（`peach.html`）
- [x] Three.js 零件选择/高亮/爆炸视图 pipeline 验证通过
- [x] **KS1**：34 solid body → 7 组 → BBOX viewer（`ks1_viewer.html`）
- [x] **CM502**：607 shell → 100 取 top100 → 4 组面数分级 → BBOX+STL viewer（`cm502_viewer.html`）
- [x] FreeCAD headless shell 分析 + STL 导出脚本（`scripts/`）
- [x] Puppeteer Thorlabs 下载脚本（支持 103MB 大文件）
- [x] 两种 STEP 格式识别（实体 vs 曲面，Phase 0.5）

### 待解决
- [ ] CM502 按手册 page 8 组件分组（待人工在 FreeCAD 中标注）
- [ ] 移动端响应式适配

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

## 实际采用方案

**路线 B（Solid Body / Shell 拆分）**：
- KS1（实体）：纯 Python STEP 解析 → 34 body → 7 组
- CM502（曲面）：FreeCAD headless 分析 → 607 shell → top 100 → 面数分级 4 组
- 两种格式共享同一个 BBOX viewer 架构，数据源不同

## 项目文件结构

```
pump-3d-viewer/
├── index.html              # 离心泵 3D 教学模型
├── peach.html              # 桃子解剖模型
├── ks1_viewer.html         # KS1 精密运动镜架 (34 body, BBOX)
├── ks1_body_map.json       # KS1 分组数据
├── cm502_viewer.html       # CM502 显微镜 (top 100/607, BBOX+STL)
├── cm502_body_map.json     # CM502 分组数据 (mm→m 已转换)
├── cad_models/
│   ├── KS1-Step.step       # 7.5MB, 34 solid body
│   ├── KS1-drawing.png
│   ├── OT1-*               # 参考用，不动
│   └── cm502/
│       ├── CM502-Step.step # 97MB, 607 shell
│       └── shells.json     # FreeCAD 分析结果 (99K)
├── ks1_bodies/             # KS1 STL 导出 (30 files)
├── cm502_meshes/           # CM502 STL 导出 (top 5)
├── scripts/                # 分析和下载脚本
│   ├── analyze_cm502.py
│   ├── analyze_cm502_v2.py
│   ├── export_shells.py
│   └── dl_cm502_long.js
├── README.md
└── FAILURES.md
```

## 运行方式

```bash
cd pump-3d-viewer
python3 -m http.server 8765
# KS1: http://localhost:8765/ks1_viewer.html
# CM502: http://localhost:8765/cm502_viewer.html
```
> ⚠️ 不能直接 `file://` 打开 — fetch JSON 会被 CORS 拦截。

## 下一步

1. CM502 按手册 page 8 组件分组（待人工在 FreeCAD 中标注）
2. 移动端响应式适配
