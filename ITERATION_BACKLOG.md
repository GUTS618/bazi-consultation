# 像素界面持续迭代

基线 ff5d962。仅允许 feat/pixel-ui-polish，保护 main、PROGRESS.md 与原始验收记录。

- [x] A1 角色元数据、PNG 预处理、内联和 SVG 回退
- [x] A2 六位原创角色
- [x] A3 十二枚像素物品
- [x] B1 六类离线报告与双主题
- [x] B2 六类工作台、排盘、会诊与下载
- [x] B3 安装与文档同步
- [x] C1 双端视觉与交互复核
- [ ] D1 热点分析与缓存
- [ ] D2 边界、并发和断连
- [ ] D3 体验与维护性

## 第一轮 · 像素资产与排盘界面

- 先验证缺少资产、首页、离线报告和安装内容时的失败，逐项实现。六位角色来自专为项目生成的原始图，按三列两行切图，沿连通边界去底并最近邻采样，输出六张 192×192 PNG、六份 64×64 SVG。14 枚手绘像素 SVG 含三币和三牌动作的单体图标。夜景图为同轮原创素材。均在本地提供，无外部图源。
- 桌面初版的表单末项孤行、手机布局留空、月亮被导航压住，以及相邻角色切片带边均已调整。增加低动效模式与两种配色，修复连续加载第二份报告时脚本变量重名导致互动失效的问题。
- `uv sync --locked` 与 `uv run pytest -v` 151 passed，原 138 项保留。用 README 的宿主环境运行 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest checks -q` 5 passed，宿主 Starlette 的 httpx 弃用警告 1 条。
- `python3 checks/pixel_e2e.py` 使用临时目录执行六组真实 `uv run interfaces/cli.py chart` 或 `cross` 及 `render-html`，生成 18 个文件，UTF-8、角色、图标、无外部依赖检查通过。真实启动 Uvicorn，首页、健康检查、六种排盘、SSE 均返回 200。SSE 使用隔离 PATH 验证无模型时的真实失败事件，不计为外部模型会诊成功。
- Chromium 在 1280 和 375 宽度下，离线报告及线上工作台分别 6/6，共 24 个场景通过。包含切换主题、填表、下载与预览同源核对、紫微飞化和星盘交互、浏览器异常及横向溢出检查。只访问本机，离线无请求。
- `git diff --cached --check`、UTF-8、常见用户路径与密钥模式扫描通过。样例均为虚拟输入，未入库会话与截屏。项目依赖和 ODbL 来源说明保持不变，`python3 scripts/check_progress.py` 返回 done。
