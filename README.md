# Bazi Consultation · 多术数排盘与交叉会诊

Python 3.12+。可离线生成八字、紫微、六爻与梅花、西方占星、韦特塔罗和三盘合参的 JSON、Markdown 及交互 HTML。需要模型解释时再启用 Codex 快速通道或主模型与 Codex 的双盲会诊。模型服务需单独授权和网络连接。

## 星罗阁本地版

六类排盘、中文导读和交互报告均在本机完成，不需要模型账号、API 密钥、Codex、FastAPI 或 Uvicorn。先安装 [uv](https://docs.astral.sh/uv/)，在项目根目录运行下面的命令。首次安装 Python 3.12+ 和锁定依赖可能需要联网。

```bash
uv run --locked --no-dev python -m interfaces.local_app
```

用浏览器打开 http://127.0.0.1:8000/ ，选择角色并填写表单。端口被占用时，在命令末尾加 `--port 0`，打开终端打印的地址。按 Ctrl+C 停止服务。已安装依赖后可断网启动。

```bash
uv run --offline --locked --no-dev python -m interfaces.local_app
```

下载的 `report.html` 可在服务关闭后独立打开。报告中的「本盘导读」用本次排盘数据说明读法，包括四柱、宫位、动爻、星体、牌位或三盘对照。它不推断吉凶，也不回答自由文本问题。问题作为笔记写入报告，分享前请检查隐私。随机摇卦与抽牌以当次报告为准。

本地版只监听 127.0.0.1，不提供会诊接口，不生成会诊凭证，不保存会话。自动查区采用离线边界数据，署名及许可见 [时区说明](references/timezone_data.md)。仅供文化交流和个人反思，医疗、投资或心理危机请寻求专业支持。

## 快速开始

```bash
uv sync --locked
uv run python -m interfaces.cli chart bazi --solar "2000-01-01 12:00" --city 北京 --gender male --out sessions/example
uv run python -m interfaces.cli render-html bazi --session sessions/example
uv run pytest -v
```

打开 sessions/example/report.html。每份排盘用独立目录。会话包含敏感信息，不应提交。目录内的 chart.json 是计算结果，chart.md 是可读版本。只有随机抽牌或铜钱起卦才需要随机源；固定 seed 仅用于塔罗复现。任何排盘均不构成医疗、投资或心理危机处置建议。

- [统一排盘示例](#多术数排盘-cli) · [占星与塔罗](#占星与塔罗) · [三盘与离线报告](#三盘对齐与离线报告)
- [统一会诊命令](#统一会诊命令) · [MCP 与 Web 服务](#mcp-与-web-服务) · [验收记录](PROGRESS.md)
- [技能入口与运行规范](SKILL.md)

## 八字兼容入口

### 1. 零幻觉确定性排盘引擎（`scripts/bazi_engine.py`）
- **三种生辰输入**：支持 `--solar` 公历、`--lunar` 农历（完整支持闰月与农历二月廿九/三十日期）以及 `--pillars` 直接输入四柱干支（内置六十甲子阴阳合法性校验）。
- **真太阳时与交界双盘保护（`scripts/solar_time.py`）**：内置中国主要城市经度表，结合平太阳时经度差与天文均时差（Equation of Time）精确换算真太阳时；支持早晚子时口径切换（`--sect 1|2`），凡遇子时敏感区间、时辰交界 ±10 分钟或节气交节 ±2 小时自动触发预警并附备选四柱对照。
- **十二长生双轨矩阵**：同时给出子平传统“阳顺阴逆”主表与《滴天髓》“阴阳同生同死/火土与水土同宫”真根气辨析提示。
- **四墓库（辰戌丑未）专题扫描**：识别水库（辰）、火库（戌）、金库（丑）、木库（未）的燥湿属性、透干入墓/临墓信号，以及六冲开库、三刑动库、六合/三合/半合闭库引化与破害动摇信号。
- **三层全量干支关系网（原局内部 / 大运×原局 / 重点流年×大运×原局）**：无短路并发检出天干五合、四冲、相生、相克、单柱盖头截脚；地支三会方、三合局、生地/墓地半合、拱合、暗合、六合、六冲、三刑、自刑、六害（穿）、六破。
- **30+ 传统神煞与空亡映射**：按年柱/日柱/月支双查天乙、太极、天月二德及合、文昌、学堂、词馆、禄神、羊刃、飞刃、驿马、华盖、将星、咸池桃花、红鸾天喜、金舆、天医、福星、三奇、魁罡、日德、金神、十恶大败、阴阳差错、孤辰寡宿、劫煞、亡神、勾绞、元辰及旬空落宫，并标明是否被大运/流年临值冲合引动。
- **严守反打分红线**：排盘脚本绝不用死板的加减分公式硬定“身强身弱”或“喜用神”，保留从格、化气格、通关气势与真假病药的完整推理空间。

### 2. 五维经典命理合参规范（`references/`）
强制双模型逐维审视以下典籍与框架，缺一不可：
1. **根气、十二长生双轨与四墓库实务**（`references/tomb_longevity_shensha.md`）
2. **《渊海子平》《子平真诠》**——月令格局、用神相神、成败救应
3. **《滴天髓》**——体用精神、源流通关、寒暖燥湿调候、真假从化
4. **《神峰通考》**——病药说（原局之病与岁运之药）、动静与盖头截脚
5. **《三命通会》**——纳音象义、日时要旨与神煞空亡随喜忌转化法则
6. **大运走势与当年重点流年专断**（默认自动锁定当前公历流年如 2026 丙午年，支持 `--target-year` 覆盖）

### 3. 双模型“真双盲初诊 → 分歧交叉挑刺 → 终审定案”（`scripts/codex_consult.py`）
- **工程级防偷看门禁**：主模型必须先将自己的独立初诊落盘为 `gemini_round1.json`（且校验 `model_role` 与非空字段），调度器才允许执行双盲 `round1` 和 `compare`。
- **四轴分歧自动检测**：对比双方在①格局类型与成败、②核心喜用/忌神五行、③四墓库开闭定性、④重点流年吉凶定级上的差异，任一存在分歧即触发 `round2` 交叉挑刺，由 Codex 与主模型互查盲点与漏看的刑冲病药。
- **严格 Structured Outputs Schema（`schemas/`）**：所有对象节点递归遵循 OpenAI 严格 JSON Schema 规范，确保 `codex exec --output-schema` 稳定输出结构化中文诊断。
- **跨平台与 Windows 进程隔离**：自动适配 Windows `codex.cmd` 与类 Unix `codex`，采用临时文件输入与脱敏错误记录、`-c mcp_servers={}`、独立临时工作目录 与进程树超时回收，杜绝管道挂死与无关服务加载耗时。

---

## 目录结构

- core/ 包含插件协议、时空转换、会诊、三盘合参及 HTML 渲染。
- engines/ 包含 bazi、ziwei、liuyao、astrology、tarot 五个插件。
- interfaces/ 提供 cli.py、mcp_server.py 和 web_api.py。
- scripts/ 保留八字兼容命令、安装程序与进度检查。
- schemas/ 与 references/ 分别存放两轮严格 JSON Schema 和各体系解读规范。
- tests/ 为核心测试，checks/ 为需要独立宿主环境的集成测试。

## 环境要求与快速开始

### 依赖准备
- [uv](https://docs.astral.sh/uv/)（自动管理 Python 3.12 与依赖，脚本内置 PEP 723 元数据）
- （可选，用于双模型会诊）已登录的 [OpenAI Codex CLI](https://github.com/openai/codex)（`@openai/codex`）

### 1. 安装为全局 Agent Skill（适配 Antigravity / Codex / 支持 `~/.agents/skills` 的 Agent）

```bash
uv run scripts/install_skill.py
```

安装完成后，在支持 Agent Skills 的对话中直接发送生辰信息（公历、农历或四柱干支 + 性别 + 出生地城市）即可自动触发四步双模型交叉会诊。

### 2. 独立命令行排盘示例

```bash
# 公历生辰 + 城市真太阳时校正
uv run scripts/bazi_engine.py \
  --solar "1995-08-16 14:35" \
  --gender male \
  --city "北京" \
  --target-year 2026

# 农历生辰（支持闰月 --leap 及农历二月廿九/三十）
uv run scripts/bazi_engine.py \
  --lunar "2023-02-15 10:00" \
  --leap \
  --gender female \
  --city "成都"

# 直接输入四柱干支
uv run scripts/bazi_engine.py \
  --pillars "甲辰 丙寅 戊戌 癸丑" \
  --gender male \
  --start-age 6
```

### 3. 双模型会诊调度 CLI 示例

```bash
# 1) 初始化会话并生成 chart.json 与 chart.md
uv run scripts/codex_consult.py init \
  --session ./sessions/demo \
  --solar "1995-08-16 14:35" \
  --gender male \
  --city "北京" \
  --question "综合分析事业财运与当年流年"

# 2) 主模型先独立写入 ./sessions/demo/gemini_round1.json（model_role=gemini），再运行 Codex 首轮独立盲测
uv run scripts/codex_consult.py round1 --session ./sessions/demo --timeout 180

# 3) 防偷看校验与四轴分歧比对
uv run scripts/codex_consult.py compare --session ./sessions/demo

# 4) 若存在分歧（needs_round2=true），启动第二轮交叉挑刺复核
uv run scripts/codex_consult.py round2 --session ./sessions/demo --timeout 180
```

单模型快速模式可在 init 后加 `round1 --mode fast --session ./sessions/demo`，只生成 `codex_fast.json`，不进入双盲比较。每次会诊使用独立新目录。已有会诊记录时，CLI 会拒绝覆盖内容不同的标准排盘文件。若 Codex 重试失败，旧结果会保留，比较和报告导出会停止使用该结果，直到对应步骤重试成功。两种模式都会向 Codex 提交问题和排盘内容，请先取得授权并去除身份信息。医疗、投资或心理危机请寻求相应专业支持。

### 4. 运行自动化测试

```bash
uv run pytest -v
```

---

## 免责声明

本项目为传统术数、天文历法及牌阵的工程化研究与文化交流工具，所有推演与分析均属传统术数取象参考，不构成医疗、法律或投资决策建议。

## License

MIT License — 详见 [LICENSE](./LICENSE)。

### 插件与时区

```python
from datetime import datetime
from core.protocol import EngineRegistry
from core.geo_time import resolve_time

chart = EngineRegistry().get("bazi").compute(solar="2000-01-01 12:00", city="北京")
time = resolve_time(datetime(2000, 1, 1, 12), 35.68, 139.69)  # 离线匹配 Asia/Tokyo
print(chart.chart_data["pillars"], time.utc, time.true_solar)
```

传入当地钟表时间、纬度、东正西负经度，可显式指定 IANA 时区。重复时刻用 fold=0/1 选第一次或第二次，跳时形成的空档会报错。UTC 为带时区的时刻，真太阳时为无时区钟表读数，均时差沿用原近似公式。原八字 CLI 的经度参数仍按东八区处理。

八字、紫微、占星和三盘合参提供完整经纬度后可省略 `--zone`。默认离线读取 timezonefinder-data 4.2026.6，现代边界有重叠或未匹配时须指定时区。遇历史边界变更也请显式指定。时区数据 © OpenStreetMap contributors，由 Timezone Boundary Builder 整理，使用 ODbL 1.0。详见[来源、许可与复核方法](references/timezone_data.md)。

全球模式在原八字命令或会诊 init 上增加 `--latitude 40.71 --longitude -74 --zone America/New_York`。此时按真实 UTC 对照东八区交节表确定年月柱及起运，按出生地真太阳时确定日时柱，重复钟表时间必须显式指定 `--fold 0` 或 `--fold 1`。单独指定经度仍走原有东八区模式。

### 多术数排盘 CLI

在仓库根目录运行。每次指定独立输出目录，生成 UTF-8 的 chart.json 和 chart.md。

```bash
uv run python -m interfaces.cli chart ziwei --solar '2000-01-01 12:00' --gender male --city 北京 --target-year 2026 --out sessions/ziwei
uv run python -m interfaces.cli chart liuyao --at '2000-01-01 12:00' --lines 977777 --out sessions/liuyao
```

紫微支持 `--lunar`、`--leap` 和全球时区参数。详见[紫微合参](references/ziwei_framework.md)。六爻用东八区时刻，六位数字按初爻至上爻排列。可将 `--lines 977777` 换为 `--method coins`、`--method time` 或 `--numbers 1 1 1`，保留返回的 values 可重放随机卦。详见[六爻合参](references/liuyao_framework.md)。

### 占星与塔罗

```bash
uv run python -m interfaces.cli chart astrology --solar "2000-01-01 12:00" --latitude 51.4779 --longitude 0 --zone UTC --house-system placidus --target-year 2026 --transit-at 2026-05-01T12:00:00Z --out sessions/astrology
uv run python -m interfaces.cli chart tarot --spread celtic --out sessions/tarot
```

占星须提供当地出生时分与经纬度。默认整宫制 whole，极圈内不使用 Placidus。按月球平均交点排盘，不带偏移的行运时刻会被拒绝；不指定行运时刻时取当前 UTC。返照按目标生日附近的精确时刻与出生地计算，可能跨年。详见[星历与宫制说明](references/astrology_framework.md)。

塔罗牌阵支持 triangle（圣三角）、choice（二选一）、celtic（凯尔特十字）、relationship（关系牌阵）。默认用系统安全随机源洗牌和抽取方向。仅在测试时加 `--seed 42` 复现。详见[牌位与统计口径](references/tarot_framework.md)。

### 三盘对齐与离线报告

```bash
uv run python -m interfaces.cli cross --solar "2000-01-01 12:00" --latitude 39.9 --longitude 116.4 --zone Asia/Shanghai --gender male --target-year 2026 --out sessions/cross
uv run python -m interfaces.cli render-html cross --session sessions/cross
```

三盘并行计算使用同一出生地钟表时间，交叉核对 UTC。目标年默认用当地 7 月 1 日中午作为行运快照，亦可用带偏移的 `--transit-at` 指定当年时刻。流年换年口径参见[三盘合参](references/cross_framework.md)。输出 cross_chart.json、cross_chart.md 和同内容的 chart.json、chart.md。

将 render-html 后的 cross 替换为 bazi、ziwei、liuyao、astrology 或 tarot，并传相应目录，可生成单文件 report.html。默认不含会诊记录；加 `--include-consult` 读取本次会诊及验盘锚点，双模型记录须先通过两份初诊的角色和内容校验。报告不加载外部资源，勾选状态不上传或持久保存。分享前检查问题与个人资料。

## 统一会诊命令

系统名取 bazi、ziwei、liuyao、astrology、tarot 或 cross。先完成排盘并审查要发送的内容。以下为两种独立使用方式，每次会诊用新目录。

```bash
uv run python -m interfaces.cli consult bazi --mode fast --session sessions/example
uv run python -m interfaces.cli consult cross --mode council --session sessions/cross
```

快速模式生成 codex_fast.json。深度模式要求主模型先独立生成符合对应首轮 Schema、model_role 为 gemini 的 gemini_round1.json；角色字段只做格式和角色校验，不能证明模型身份。默认自动执行初诊、比较和有分歧时的二轮。可用 --stage round1、compare、round2 分步执行，或用 --force-round2 强制复核。主模型应按 [SKILL.md](SKILL.md) 另行完成自身的二轮回应。失败时不要把测试记录当作真实模型结果。

## MCP 与 Web 服务

这两个适配器使用宿主已有的 Python 包。核心 uv.lock 不安装服务栈。验证组合为 Python 3.12、官方 mcp 1.29.0、FastAPI 0.141.1、Uvicorn 0.52.1、Starlette 1.6.0 与 httpx 0.28.1。宿主的 HTTP 客户端依赖链含 MPL-2.0 的 certifi，未将其加入项目，部署前请独立审核宿主环境。不要将下列命令直接用于不受信任的公共网络。

在已配置上述包且与项目 Python 版本相同的宿主中，从仓库根目录运行。示例为 Bash，PYTHONPATH 仅在当前终端生效。

```bash
uv sync --locked
export PYTHONPATH="$PWD:$(uv run python -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
export PYTHONIOENCODING=utf-8
python3 -m pytest checks -v
python3 -m interfaces.mcp_server
```

MCP 客户端用 stdio 启动上面的最后一条命令，传入相同环境。工具 bazi、ziwei、liuyao、astrology、tarot、cross 返回结构化事实。render_html 接受 system 和原样 chart 对象，返回离线 HTML 字符串。工具不启动模型，不接受本机文件路径。

Web 服务在另一终端使用相同环境运行 `python3 -m uvicorn interfaces.web_api:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`。仅限单用户、本机、单进程。若共享使用，须自行配置访问控制、加密传输与限流。

- GET /health 返回服务状态。
- POST /chart/{system} 接受 JSON，字段使用 CLI 参数名中的下划线形式，例如 target_year。默认不留会话。加 ?prepare=true 可取得一次性 ticket，供会诊复用同一张盘，避免重复抽牌。服务内存最多暂存 64 份，十分钟后凭证失效，在后续访问时清理。
- POST /consult 接受 ticket 和 mode，fast 仅调用 Codex，council 还须提供主模型独立初诊对象 primary，可选 force_round2。先核对授权，此接口向外部模型发送排盘。SSE 依次发送 round1、按需 compare 和 round2，最终以 done 或 error 结束。HTTP 200 只表示流已建立，必须检查最终事件。网页可以中途取消，关闭连接时服务会终止本轮本机 CLI 进程树。已发给模型的内容不能撤回，凭证也不会恢复。

Web 请求体上限为 96 KiB，超过时返回 413。遇到重叠时区时，422 响应包含 `zones` 候选名称，网页提供可点击选项。请选择原始记录采用的时区后重新排盘。重复钟表时刻用 fold 选择第一次或第二次。极圈内 Placidus 无解时请改用整宫制。

```bash
curl -sS -H 'Content-Type: application/json' -d '{"spread":"triangle"}' 'http://127.0.0.1:8000/chart/tarot?prepare=true'
curl -N -H 'Content-Type: application/json' -d '{"ticket":"替换为上一步的一次性凭证","mode":"fast"}' http://127.0.0.1:8000/consult
```

## 星罗阁像素工作台

沿用上方「MCP 与 Web 服务」的宿主环境。首次启动时在仓库根目录执行以下命令。

```bash
uv sync --locked
export PYTHONPATH="$PWD:$(uv run python -c 'import sysconfig; print(sysconfig.get_path("purelib"))')"
export PYTHONIOENCODING=utf-8
python3 -m uvicorn interfaces.web_api:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

浏览器打开 http://127.0.0.1:8000/ 。选角色后填写工作台，生成结果可预览、复制排盘原文或下载完整的单文件报告。六爻和塔罗每次提交重新起卦或抽牌，下载直接保存刚才的盘。排盘和下载均不需要模型。会诊需本机已登录的 Codex，深度模式还须独立主模型的首轮 JSON。会诊成功后下载的报告会包含会诊内容，分享前注意隐私。排盘接口可加 `?report=true`，会诊请求可传 `"report": true`，分别在 HTTP 响应及 SSE 的 done 事件中返回 report_html。默认接口保持精简。

### 替换角色

将授权使用的正方形透明 PNG 放在 `assets/pixel/characters/`，文件名选 bazi、ziwei、liuyao、astrology、tarot 或 cross，加 .png 即可。刷新网页或重新生成报告即可生效。删除 PNG 则回退到同名 64×64 SVG。已下载的离线文件不会被修改。

白底、浅米白底或透明的 8 位 RGB/RGBA 非隔行 PNG 可以使用 `uv run python scripts/process_pixel_assets.py portrait.png bazi` 处理。工具从边界去底，保留封闭高光，居中后最近邻缩放至 192×192。先用 `--output` 指定预览目录可避免覆盖现有文件。角色参数改为 sheet 可切分按上述顺序排列的三列两行原图。加 `--fallback` 同时更新 SVG。角色文案、主题色见 `core/pixel_assets.py`，物品位于 `assets/pixel/items/`。

在上述宿主环境中另有 Playwright 和 Chromium 时，可执行 `python3 checks/pixel_e2e.py`。可选 `--captures` 指定仓库外截屏目录。该检查实际启动临时本地服务，覆盖六类排盘、下载、离线交互与两个宽度。会诊部分只验证真实 HTTP 流和缺少模型命令时的失败提示，避免自动消耗模型额度。

## 可选的三小时巡检

当前只提供可安装脚本，未部署 GitHub 定时任务。需常驻的 Linux 主机，带用户 crontab、Git、uv、已登录的 Codex CLI，以及上面用于 Web、MCP 和浏览器验收的宿主 Python。仅在信任仓库写入者的专用环境运行。用专用账号预先配置 Git 身份验证并限制可推送分支。不要把令牌写在远端 URL 或 crontab。先在该主机独立检出 feat/pixel-ui-polish，保持目录可用。以下命令按需选择，安装不要求修改默认分支。

```bash
python3 scripts/pixel_iteration.py --verify
python3 scripts/pixel_iteration.py --print-cron
python3 scripts/pixel_iteration.py --install
```

`--install` 幂等更新单条 `0 */3 * * *` 任务，遵循主机时区。用 `crontab -l` 检查。每轮以非阻塞文件锁避免重叠，在临时单分支克隆读待办和 Git 状态。没有未勾选项时在调用模型前退出。有待办才会调用模型并可能消耗额度。只接受包含待办证据、实现和测试的改动，门禁通过后普通推送到 feat/pixel-ui-polish。保护原 25 项记录、锁文件、调度器和工作流。请在宿主定期检查 cron 日志。模式扫描无法识别所有个人信息，请只使用虚拟样例。

手动单次运行用 `--run`。检测到模型额度用尽会在 Git 元数据目录记录暂停状态，补充额度后用 `--resume` 恢复。超时或验收失败时不提交，临时克隆随即清理。停止任务用 `--uninstall`。首次部署真实模型前请审核授权、依赖和宿主网络限制。运行 `uv run python -m checks.pixel_bench` 查看本机基准。
