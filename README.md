# 澳门威尼斯人建筑群｜固定机位光照渲染

`cotai-massing-render`（R2）从 Rhino v03 派生网格渲染同一高位透视的日光与午后暖光。只改变照明参数；模型、视角、构图及基础配色相同。本项目不加人物。

- [Skill 规则](.agents/skills/cotai-massing-render/SKILL.md) · [复测输入](examples/input/cotai-v03-mesh.3dm)
- 正式光照对照：[日光](examples/output/r2-daylight.png) · [午后暖光](examples/output/r2-late-afternoon.png)
- [测试记录](tests/test-log.md) · [R2 实际命令及返回](tests/lighting-execution.txt)
- 进度版分析图：[屋顶俯视](examples/output/plan.png) · [轴测](examples/output/axo.png) · [透视](examples/output/perspective.png) · [旧版命令](tests/execution.txt)

## 复跑

验证环境：Windows、Python 3.12、rhino3dm 8.35.0、NumPy 2.3.5、Pillow 12.3.0。安装依赖后可离线运行，不需 Rhino GUI、Codex 或图像 API。以项目根目录为当前目录：

```sh
python -m pip install rhino3dm==8.35.0 numpy==2.3.5 Pillow==12.3.0
python scripts/render_lighting.py --model examples/input/cotai-v03-mesh.3dm --lighting daylight --output examples/output/retest-daylight.png
python scripts/render_lighting.py --model examples/input/cotai-v03-mesh.3dm --lighting late-afternoon --output examples/output/retest-late-afternoon.png
```

在 DeepSeek Harness 中复跑时，把项目目录打开为工作目录，并明确要求代理先读取上面的 Skill 文件、再实际执行渲染命令、打开 PNG 并报告结果。原执行记录使用的是「代理读取 Skill 后实际执行」，不是平台原生 Skill 选择器调用。复跑使用新文件名。

## 来源和限制

场景源自课程 Rhino 建筑群模型的 v03 网格；未打包原始航拍或外部影像。细化参考 [Esri World Imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer)。这是本地脚本计算的三维渲染，并非 Rhino 原生渲染器或实景摄影；色彩、建筑细节、连廊尺寸和光照为表现设定，不作为测绘或日照实测数据。旧版俯视只表达可见屋顶，不是完整地面总平面。
