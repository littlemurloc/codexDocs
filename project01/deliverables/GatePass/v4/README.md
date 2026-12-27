# 山门关卡 · Blender 布局同步

> 历史记录。2026-12-27 已清理临时 Y3 工程。下文旧路径和还原命令仅供追溯。正式场景见 [第一章 V9](../../Chapter01/v9/README.md)。

当前 Y3 副本为 GateWalkLab 的 test 关卡。地图已恢复第三版的摆件布局，保留了两棵小树下的 8 个地面阻挡格。游戏试跑使用的额外三条路线已撤下，原 main.lua 已恢复。HDR、材质、地形高度和正式工程均未修改。

## 使用

1. 打开 GatePass.blend，另存一份。移动 G3_Pine 系列松树，按 Z 轴旋转或等比缩放，保存。Example.blend 展示了两棵树的调整。
2. 让 Y3 打开 GateWalkLab 的 test 关卡，等地图加载完成。在本目录打开 PowerShell，执行下面的第一行预览差异。确认后运行第二行应用示例。第三行可以恢复原布局。

```powershell
python -B from_blend.py Example.blend
python -B from_blend.py Example.blend --apply
python -B from_blend.py GatePass.blend --apply
```

把 Example.blend 换成自己保存的文件即可。脚本从磁盘读取 .blend，不读取 Blender 中尚未保存的编辑。可通过 --blender 指定 blender.exe。默认使用本机 Y3 MCP 端口 8765。需要保留相邻 v3 目录和原有工程路径。应用会保存当前试跑地图，包括其他尚未保存的改动。同步期间请勿同时编辑该关卡。

## 本轮范围

- 从 Blender 场景读取 15 个现有实例，按名称、摆件 ID、模型 ID 核对。支持现有 10 棵松树的位置、绕 Z 轴旋转、正等比缩放，以及树干的地面阻挡。模型网格、材质、场景中其他模型的布局、新增和删除实例、地形与玩法标记均未纳入同步。
- 位置使用 Blender 米制世界坐标，允许横坐标绝对值 2.8 至 13 米，纵坐标在 [-12,-9]、[-1.25,0.8]、[5.25,12]。树干之间至少相隔 1.1 米。缩放范围为 0.55 至 1.6。树底须与山门地形的设计高度相符。平地 Z 为 0，坡地高度按 build.py 中的 ground_z 校验。树冠之间不会自动避让。
- 脚本只写入变化的变换和 ground 标志。每轮写入前在 tmp/Y3BridgeLab/sync-backups 保存原地图文件及摆件、格子快照。与当前布局不一致的手工地面阻挡会触发停止。其他标志位保留。再次执行相同布局不会写入。识别到不支持的物件变换时会停止，网格顶点编辑不会被应用。
- 旧算法仅测试格心是否落在树干半径内。半径 0.324 米的小树位于四格交点时，最近格心相距约 0.354 米，因而漏判。现在脚本设置 0.36 米的最小阻挡半径，并单独核对每棵树中心所在格。

## 证据

双击 routes.html 查看实机路径。两轮均完成过桥入区、绕墙、上坡和三条穿林路线。以 0.25 秒一次的单位位置作线性插值，分别估算到达树干横坐标时的偏移量。它不代表角色模型到树干表面的精确距离。

- baseline.log 与 example.log 是两轮游戏日志，运行 `python -B compare_runs.py` 可重算 routes.json。
- verified.json 记录恢复后与原始快照比对的结果。example-apply.json 与 restore.json 记录示例布局和复原操作。
- `python -B test_sync.py` 运行离线测试。probes.lua 为本次使用的六路线测试脚本，仅作留档。
