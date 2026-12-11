# 项目规范入口

本仓库是 Blender 场景制作项目。任何 agent 在此项目中工作前，先读本文件，再按需读取下方规范原文。

## 规范文件索引

| 文件 | 性质 | 作用 |
|---|---|---|
| `docs/Blender_Agent_场景制作与视觉验收指南.md` | **规范性指导文件（强制遵守）** | 场景制作全流程工序、视觉纠偏、验收记录、交付目录约定 |
| `docs/WORKLOG.md` | 环境基线与工作记录（随任务更新） | Blender 版本、计算设备、验证证据、升级/回滚步骤、未验证项 |
| `docs/METHOD_识图.md` | **参考图识读流程（开建前必读）** | 网格测量 → 结构判读 → 相机初解 → 叠加打分 → 逐层推进；含二维占位表模板 |
| `docs/METHOD_单视图测量.md` | **定位方法（有文献依据）** | 三正交灭点定相机 K/R、一个已知长度定尺度；含已验证的求解器与两个数学陷阱 |
| `tools/vp_camera_solve.py` | 相机反解器 | 三个灭点 → 焦距/主点/yaw/pitch/旋转矩阵（自检通过，误差 1e-16） |
| `tools/ref_grid.py` | 测量工具 | 给参考图叠加归一化网格，读点精度约 ±0.01 |
| `tools/overlay_diff.py` | 验收工具 | 参考图 vs 渲染的 50% 叠加、差分热图、带网格上下对照 |
| `tools/blender.cmd` | 启动入口 | 固定版本路径 + 隔离配置目录 + 透传参数 |
| `tools/verify_env.py` | 环境探针 | 采集版本/引擎/设备/色彩管理事实，可做最小渲染烟雾测试 |
| `tools/fetch_blender.py` | 下载器 | 断点续传 + sha256 校验（本机 curl/Invoke-WebRequest 的 TLS 不可用） |

规范原文为只读基线，sha256 `dd6f93a2f5318e45158a3c673f5147fe6bd7d703c04f40995f58f44f835c06c7`。需要修订时新增版本文件或在本文件记录偏离理由，不要就地改写原文。

## 强制要点（摘自规范，执行时不得省略）

1. **交付类型先定**：单镜头场景 / 多镜头或漫游场景 / 游戏引擎场景，三者的验收范围不同。单张参考图不能确定背面与真实尺度，补全内容必须标为假设。
2. **工序顺序**：检查初始化 → 白模与相机匹配 → 资产方式选择 → 主体建模与布景 → 材质 → 氛围灯光 → 低成本渲染纠偏 → 正式输出与重开验证。构图与主要形状未定案前，不投入细节与高采样。
3. **一次只验证一个主要假设**：不同时改相机、灯光、曝光和材质；每轮记录假设、实际变更、前后图与保留/撤回决定。
4. **验收以实际图像为准**：命令成功、对象存在、文件保存都不能证明画面达标；必须真实打开视口、相机和渲染图进行对照。
5. **视觉与工程分开记录**：视觉状态只用 `pass / fail / unclear`；`unclear` 必须补证据，不得视为通过。禁止输出「相似度 90%」这类无定义数字。
6. **不虚报完成**：不通过降低目标、隐藏缺陷或用概念图代替实际渲染来宣布完成；未验证内容必须写入交付记录。只用当前场景自身照明下的实际渲染评价氛围。
7. **保存检查点**：脚本区分「可重复更新 / 一次性搭建 / 完整重建」；超时不等于失败，先读状态再决定继续、局部修复或回滚，避免重复创建几何或启动冲突作业。
8. **权限边界**：常规可逆操作在既有授权内连续执行，阶段验收由 agent 自检；只有缺失信息会实质改变成果、方向冲突或权限障碍时才提问。不重置已有工程、不覆盖用户成果、不强装工具。

## 环境（固定，勿擅自更改）

| 项 | 值 |
|---|---|
| Blender | **5.2.3 LTS**（便携版，`D:\tools\blender-5.2.3-windows-x64\blender.exe`） |
| 启动方式 | **一律用 `tools\blender.cmd`**，不要直接调 `blender.exe` |
| 用户配置 | `env\blender-user`（由 `BLENDER_USER_RESOURCES` 隔离，已被 .gitignore） |
| 计算设备 | RTX 4060 Laptop：CUDA / OptiX 可用；CPU 为 Intel Core Ultra 5 125H |
| 色彩管理 | AgX / sRGB |
| 旧版本 | 4.2.3 保留在原位置，不要动 |

调用约定：

```text
tools\blender.cmd --version
tools\blender.cmd -b --factory-startup --python tools\verify_env.py -- --render renders\x.png
tools\blender.cmd -b scene.blend --python script.py
```

**不需要常驻 GUI Blender**：每次操作是独立进程（打开 → 改 → 保存 → 退出），状态存在 `.blend` 里。已用 `tools\roundtrip_check.py` 双进程验证保存/重开/渲染一致。唯一例外：用户自己开着同一个 `.blend` 时不要同时写，会互相覆盖。

踩过的坑（改环境前先看）：

- **不用 MCP**。本项目通过 `tools\blender.cmd` + bpy 脚本驱动 Blender；MCP（`mcp-for-blender`）已评估并放弃，理由与实测细节见 `docs/WORKLOG.md`「MCP 接入评估」。
- **不要用提权做工作区内的事**。提权进程创建的文件不带沙箱能力 SID，普通进程之后读不到、删不掉；提权只用于工作区之外的写入。
- 本机 `curl.exe` / `Invoke-WebRequest` 的 TLS 握手会被执行沙箱拒绝（`SEC_E_NO_CREDENTIALS`），下载改用 `tools\fetch_blender.py`（OpenSSL 实现）。
- `tools\blender.cmd` 必须是纯 ASCII：`cmd.exe` 按 OEM 代码页解析，中文注释会破坏执行。
- PowerShell 执行策略禁止运行 `.ps1`，所以入口用 `.bat/.cmd`。
- `D:\tools` 在工作区外，写入需要一次性提权；日常只读调用不受影响。
- `RenderSettings.engine` 枚举不含 `CYCLES`，判断 Cycles 可用性要用 `get_devices()` 或直接赋值。

## 交付目录约定

```text
delivery/
  scene.blend
  renders/
  source/          # 需要复现、批量变体时附带
  dependencies/    # 未打包的必要依赖
  exports/         # 用户要求的引擎交换文件
  README.md        # 打开方式、已验证项目、来源、限制
```

## 最小工作记录

按规范第 10 节维护工作记录（用户目标、交付类型、当前工程与版本、当前阶段、已固定约束、已采用假设、已通过的检查及证据路径、最高优先级缺陷、运行中作业、下一项修改、未验证内容）。任务简短时压缩成几行即可，不必为空模板创建文件。
