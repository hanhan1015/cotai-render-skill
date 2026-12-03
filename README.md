# 澳门威尼斯人建筑群｜出图 Skill

`cotai-massing-render` 从同一 Rhino 三维网格场景输出屋顶俯视平面、平行轴测和高位透视，表现建筑排布与跨连贯公路连廊。

- [Skill 规则](.agents/skills/cotai-massing-render/SKILL.md)
- [可复测输入](examples/input/cotai-v03-mesh.3dm)
- 输出：[屋顶俯视平面](examples/output/plan.png) · [轴测](examples/output/axo.png) · [高位透视](examples/output/perspective.png)
- [测试记录](tests/test-log.md) · [执行命令与结果](tests/execution.txt)

## 运行方法

已验证环境：Windows、Python 3.12、rhino3dm 8.35.0、NumPy 2.3.5、Pillow 12.3.0。安装依赖后，出图可离线运行；不需启动 Rhino GUI 或使用图像 API。

```shell
python -m pip install rhino3dm==8.35.0 numpy==2.3.5 Pillow==12.3.0
python scripts/render.py --model examples/input/cotai-v03-mesh.3dm --view axo --output examples/output/axo-retest.png
```

要用 Agent 复测：打开项目，显式选择 `cotai-massing-render`；如果平台没有技能选择器，明确要求代理先读取上方 Skill 源文件，再遵照规则实际执行。不得把后一个办法记为平台原生技能调用。已交付图片不覆盖；每次复测用新输出路径。

## 来源和限制

场景来自本人 Rhino 课程建筑群模型的 v03 派生网格。原始航拍及外部影像未打包。细化参考 [Esri World Imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer)；体量、立面节奏、屋顶与连廊为近似表现，不是测绘。俯视图是可见网格投影，不能替代完整的地面总平面。本项目聚焦建筑排布与连接关系，不包括人物及经核实的地面通行面。

本项目的实际运行证据来自 DeepSeek Harness：代理读取仓库中的 Skill 文件并执行本地出图脚本。未使用 Codex，也未使用平台原生 Skill 选择器。
