# 废弃神殿中庭 — 交付说明

## 打开方式

```text
tools\blender.cmd scenes\temple\temple.blend        # 打开 GUI 工程
```

工程依赖 `assets/textures/` 下的贴图（相对路径），请连同该目录一起搬运。

## 文件

| 文件 | 说明 |
|---|---|
| `scenes/temple/build.py` | 场景构建脚本（完整重建型，重复运行安全） |
| `scenes/temple/render.py` | 渲染脚本（路径一律绝对） |
| `assets/textures/` | Poly Haven CC0 贴图 3 套 + `manifest.json`（来源/作者/许可） |
| `renders/temple_v1..v9.png` | 迭代记录（960×540） |
| `renders/temple_final_1080p.png` | 最终交付图（1920×1080，128 spp + 降噪） |
| `renders/compare_ref_vs_final.png` | 参考图 vs 成果 上下对比 |

## 外部素材与许可

全部来自 [Poly Haven](https://polyhaven.com)，**CC0**，无需署名（此处仍记录作者以便追溯）。清单见 `assets/textures/manifest.json`：

| 用途 | 资产 | 贴图 |
|---|---|---|
| 墙面（灰泥覆石） | `plaster_stone_wall_02` | diffuse / rough / normal（2K） |
| 柱身与拱券（老旧砂岩） | `old_sandstone_02` | diffuse / rough / normal（2K） |
| 地面（海岸沙） | `coast_sand_02` | diffuse / rough / normal（2K） |

几何仍全部由 `build.py` 程序化生成，贴图仅用于表面细节。UV 使用盒式投影（按面法线主轴），因此物体之间存在可见接缝，且不符合雕饰级的 UV 布局。

## 已验证项目

- 构建脚本可重复运行：对象 195 / 网格 171 / 灯 20 / 约 10.9k 三角面
- Cycles GPU（OptiX）渲染成功；540p/48spp 约 40 s，1080p/128spp 约 8 分钟
- 贴图加载成功（`TEXTURES wall=True column=True sand=True`）

## 与参考图的差距（诚实记录）

| 项 | 状态 | 说明 |
|---|---|---|
| 主体关系：左门龛 / 中碎石 / 右拱廊 | pass | 相对位置与纵深成立 |
| 暖冷分离（左暖橙 / 右冷蓝） | pass | 核心色彩结构已复现 |
| 体积雾与门洞光束 | pass | 有可见散射与体积光 |
| 表面细节（贴图） | partial | 石材质感可读，但无雕饰级法线细节 |
| 构图关键点位置 | **pass** | 经 `cam_sweep.py` 六组候选实测选定：门龛中心 ≈0.21（参考 0.20）、主拱顶点 ≈0.55（参考 0.55）、碎石顶点 ≈0.33、视平线 ≈0.78。均为**目测估计**，非像素测量 |
| 暗部与饱和 | **partial** | 已改 AgX Punchy + 洋红环境 + 远端冷光，暗部有色彩层次；仍不如参考图饱和 |
| 建筑细部 | **partial** | 已加程序化雕饰：科林斯式柱头（两圈茛苕叶+涡卷+倒角顶板）、多层线脚檐口与踢脚、藻井顶棚、拱券叠层线脚与拱心石。仍是粗粒度的体块雕饰，非雕花级 |
| 拱后暗部层次 | **partial** | 已有掠射冷蓝渐变，但背墙偏平，缺参考图的柱列叠层 |
| 倒塌雕像 / 栏杆 / 立灯 | **fail** | 未建 |

## 已知限制

- 单镜头验证；反打方向与次要区域未建模，不可用于漫游或游戏引擎
- 盒式 UV 投影，物间有接缝；导出引擎需重新展开 UV
- 未做碰撞、LOD、面数预算评估

## 雕饰实现方式（v13–v15）

| 构件 | 做法 | 函数 |
|---|---|---|
| 科林斯式柱头 | 颈环 + 钟形锥 + 两圈（8/10 片）程序化茛苕叶（网格面卷曲 + Solidify）+ 倒角顶板 + 四角涡卷 | `build_capital()` / `add_leaf()` |
| 多层线脚檐口 | 2D 轮廓（10 点）沿 X 挤出，含三层次级线脚 | `build_molding()` + `CORNICE_PROFILE` |
| 踢脚线脚 | 同上，另一套 8 点轮廓 | `BASE_PROFILE` |
| 藻井顶棚 | 细分网格 → `inset_individual` → 内面上抬 0.26 → Solidify | `build_coffered_ceiling()` |
| 拱券叠层线脚 | 主拱外再叠两道递减拱带 + 拱心石 | `build_arch_moldings()` |

代价：对象数 197 → 338，三角面 10.8k → 18.6k，540p 渲染 47 s → 60 s。

## 下一步优先级

1. 拱廊背墙分层：加壁柱/壁龛，打破现在的大平面
2. 柱头叶饰加密与层次（当前远看成立、近看粗糙）
3. 补倒塌雕像与前景布片/残骸，完成叙事
4. 顶棚藻井加深并加中心浮雕

## 机位选择方法

`scenes/temple/cam_sweep.py` 可批量试机位（默认 6 组 + 3 组微调），输出到 `renders/cam_test/`。
本轮据实测在 d2 机位定稿：`cam=(-5.0, 2.2, 1.72)`、`target=(9.5, -4.2, 3.9)`、`lens=18mm`。
