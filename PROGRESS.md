# 中西方多术数确定性排盘与双模型交叉会诊平台
STATUS: ALL PHASES COMPLETED & VERIFIED

## 每轮执行规程
先查本文件、git status、git log -n 5 --oneline。若下列 25 项全勾选，且顶部状态为 ALL PHASES COMPLETED & VERIFIED 并有最终全量实测通过记录，只报告“所有阶段已完成并验证通过，本次定时巡检无需改动”。在 feat/multi-divination 分支续接，遇未完成改动先跑测试诊断，保留有效工作。每轮优先完成首个未完成阶段，过长时仅提交已验证子项。
逐模块先写失败测试，确认 RED 后实现 GREEN。先 uv run pytest -v 全绿，再真实 CLI、服务或文件实测，检查退出码、UTF-8 内容与准确性，审计隐私与协议后记录命令、结果并勾选、提交。禁止只跑 mock、跳过失败、无意义提交或发布未验证的完成声明。
保留原 27 项测试和旧 CLI、导入接口。新增代码依赖仅限 MIT/BSD/Apache-2.0，仅 timezonefinder-data 官方时区边界数据获准使用 ODbL 1.0 并须保留来源与署名，审查传递依赖，禁 GPL/AGPL、kerykeion、pyswisseph、swisseph。排盘用确定性 Python，随机用 secrets，禁止心算或机械打分判强弱吉凶。新增两轮 Schema 全部接入 tests/test_schemas.py 递归检查，object 禁止额外属性且 required 覆盖全部属性，禁止 minItems/maxItems/minLength 等。文件及子进程 UTF-8，虚拟样例，不存个人信息、本机绝对路径、凭证或会话。温和非宿命表达，医疗、投资、心理危机引导专业支持。

## Phase 1 通用内核与全球时空
- [x] 1.1 core/protocol.py 定义 ChartPacket、DivinationEngine 与 EngineRegistry。
- [x] 1.2 core/geo_time.py 全球坐标、timezonefinder、zoneinfo 历史 IANA 时区、UTC、真太阳时，保留中国城市及旧接口。
- [x] 1.3 core/council.py 快速单模型与双盲深度会诊，主模型落盘、角色非空门禁、分歧比较、二轮质询、跨平台 Codex 及超时进程树清理。
- [x] 1.4 engines/bazi 首个插件，保留 scripts/bazi_engine.py、scripts/codex_consult.py。
- [x] 1.5 全量测试、旧 CLI 和注册表 bazi 实排验证。

## Phase 2 东方双核心
- [x] 2.1 engines/ziwei 参考 MIT iztro，纯 Python 公农历真太阳时、十二宫、十四主星、六吉六煞、禄存天马红鸾天喜、生年与宫干飞星禄权科忌、三方四正夹宫、十年大限流年。references/ziwei_framework.md 三合飞星合参、双轮严格 Schema、至少十组标准黄金盘全部匹配。
- [x] 2.2 engines/liuyao 铜钱、时间、报数、指定卦，本变互、京房纳甲、世应六亲六神、月建日辰旺衰旬空伏神、进退神、动爻生克冲合与三合局。references/liuyao_framework.md 增删卜易及卜筮正宗、双轮严格 Schema。
- [x] 2.3 全量测试与两类真实 CLI 各生成 chart.json、chart.md，中文完整、递归校验通过。

## Phase 3 西方双核心
- [x] 3.1 engines/astrology 使用 MIT astronomy-engine 与 geo_time，日月至冥王星十星、南北交点、ASC/MC 黄经星座度数、Whole Sign/Placidus、庙旺落陷、合冲刑拱六合及容许度、行运、太阳返照、临界预警。references/astrology_framework.md 古典与现代心理合参、双轮严格 Schema。
- [x] 3.2 engines/tarot 韦特 78 张大小阿卡纳花色元素数字正逆牌义，secrets 洗抽及固定测试 seed，圣三角、二选一、凯尔特十字、关系牌阵，牌位权重、元素统计、数字及大牌共鸣矩阵。references/tarot_framework.md 与双轮严格 Schema。
- [x] 3.3 全量测试、J2000 等标准历元日月上升误差各 <0.05°、依赖锁审计、双 CLI 实排 JSON 与 Markdown。

## Phase 4 三盘共振与离线报告
- [x] 4.1 core/cross_validate.py 一次生辰地点并行八字紫微占星，cross_chart.json/md 结构事实及同年行运流年大限对齐表，cross_round1/2 严格 Schema 提炼共振与独有视角。
- [x] 4.2 core/html_report.py 纯 Python 离线单文件，水墨四柱色卡、可点击十二宫、六爻本变 SVG、交互星盘行星相位 SVG、塔罗牌阵、双模型折叠、验盘打卡与免责。
- [x] 4.3 全量测试与六类真实 HTML 验证结构、SVG 渲染、无 CDN、无乱码。

## Phase 5 一核多端
- [x] 5.1 interfaces/cli.py 统一 chart、consult、cross、render-html 覆盖五术与共振。
- [x] 5.2 interfaces/mcp_server.py 官方 mcp FastMCP 仅提供排盘起卦抽牌、跨盘汇总、报告渲染。
- [x] 5.3 interfaces/web_api.py FastAPI REST 与 SSE 会诊进度，fast/council、输入校验及安全护栏。
- [x] 5.4 SKILL.md 总路由、README.md 与 scripts/install_skill.py 全量同步 core、engines、interfaces、scripts、schemas、references 和技能文件。
- [x] 5.5 全量测试、TestClient 全 API 和 SSE、真实 MCP 工具列表调用、临时安装并从外部目录 uv run 独立执行。

## Phase 6 全链路发布门禁
- [x] 6.1 uv run pytest -v 零失败零错误。
- [x] 6.2 虚拟 bazi、ziwei、liuyao、astrology、tarot、cross 六场景真实 CLI 与 render-html 生成有效 chart.json、chart.md、report.html。
- [x] 6.3 虚拟八字及占星或共振各一组真实双模型 init → round1 → compare → 按需 round2，Codex strict Schema 中文 JSON 合规。
- [x] 6.4 MCP 和 FastAPI 真实启动并响应请求。
- [x] 6.5 全仓本机路径、个人隐私、依赖与锁文件协议最终审计。
- [x] 6.6 逐项附全部命令及结果摘要，另起一行记录 FINAL E2E: PASS 或 FINAL E2E: FAIL，全部通过后才将顶部改为 STATUS: ALL PHASES COMPLETED & VERIFIED 并提交。

## 验证记录

### Phase 1 首轮检查点
- 基线 25 通过、2 项 Windows 专用断言在 Linux 失败。保留 Windows 分支，POSIX 使用实际 shell 父子进程和独立进程组。先运行新测试确认缺少 core 模块及状态检查器，随后实现。Linux 下 `uv run pytest -v` 42 通过，0 失败，含原 27 项。Windows 尚未实机复测。
- 虚拟输入。临时目录 d 内执行 `uv run scripts/bazi_engine.py --solar "2000-01-01 12:00" --gender male --city 北京 --target-year 2026 --out "$d/chart.json" --md "$d/chart.md"` 与 `uv run scripts/codex_consult.py init --solar "2000-01-01 12:00" --gender male --city 北京 --target-year 2026 --session "$d/session"` 均退出 0。
- `uv run python -c 'from core.protocol import EngineRegistry; print(EngineRegistry().get("bazi").compute(solar="2000-01-01 12:00", gender="male", city="北京", target_year=2026).chart_data["pillars"] )'` 输出己卯、丙子、戊午、戊午。逐项比对两套 CLI 的 JSON 与 Markdown 和插件结果一致，真太阳时 11:41:48，无乱码。缺少 gemini_round1.json 时真实 round1 如期拦截，无结果文件。
- 1.2 已实现坐标范围校验、显式 IANA、历史夏令时、fold 与空档、UTC 与真太阳时。实测 2000-01-01 当地 12:00 东京与纽约分别为 03:00、17:00 UTC。timezonefinder 代码 MIT，边界数据为 ODbL，未获例外授权前禁止增加该数据依赖。已支持外部已安装的查区接口，本机仅验证缺少该库时明确报错和显式时区回退，未验证自动查区，保留未勾选。
- 隐私与协议检查：git diff --cached --check 通过，未检出用户目录绝对路径，未提交会话。锁文件仅新增 tzdata（Apache-2.0），既有 typing-extensions 为 PSF-2.0，无 GPL/AGPL 包。工作流 actionlint 校验通过。
- 1.3 编排、门禁、独立临时目录、fast/council 路由及超时回收已实现。真实 `uv run scripts/codex_consult.py round1 --mode fast --session "$d/session" --timeout 120` 超时并回收进程，最小 Codex 探针确认代理 HTTP CONNECT 403，尚未获得真实模型 JSON。待允许网络访问后续验，禁止标记真实会诊通过。1.5 指定的回归与旧 CLI/注册表验收通过，Phase 1 整体待 1.2、1.3。

### Phase 1 全球时区接入
- 先新增纽约立春交界测试，确认旧接口不支持 zone，再完成八字插件与两条 CLI 接入。uv run pytest -v 43 通过。临时目录 d，参数 args=(--solar '2024-02-04 03:45' --latitude 40.71 --longitude -74 --zone America/New_York --target-year 2026)，执行 `uv run scripts/bazi_engine.py "${args[@]}" --out "$d/a.json" --md "$d/a.md"` 和 `uv run scripts/codex_consult.py init "${args[@]}" --session "$d/run"` 均成功。cmp 核对两份 JSON 和 Markdown 逐字节一致。UTC 08:45，真太阳时 03:34:52，交节后 17.9 分钟。未引入新包，未记录个人数据。自动坐标查区许可限制仍在，模型网络复查仍为 HTTP CONNECT 403。

### Phase 2.1 紫微
- RED：注册表无 ziwei，公农历共用解析与 interfaces.cli 不存在。GREEN：uv run pytest -v 74 项通过。独立 iztro 2.7.1（MIT，临时环境生成，不加入运行依赖）参考盘 26/26 匹配，覆盖五局、十二时辰、男女、闰月前后半月。逐宫比对宫名干支、大限、主辅星、红鸾天喜和生年四化；宫干飞星另测落宫一致性。详见 tests/fixtures/README.md。
- 实测 `uv run python -m interfaces.cli chart ziwei --solar "2000-01-01 12:00" --gender male --city 北京 --target-year 2026 --out "$d/ziwei"` 退出 0。JSON 和 Markdown 命身同午、土五局、十四主星、十二宫四十八条宫干飞化，中文无乱码。两份 Schema 递归通过，未加入外部依赖。接口为后续验收预先提供 chart 子命令。

### Phase 2.2–2.3 六爻、梅花与双 CLI 验收
- RED：注册表缺少 liuyao，CLI 无此分支。GREEN：`uv run pytest -v` 84 通过，含全部 64 卦唯一归宫、八宫各八卦、世应、伏神、乾变坤纳甲、旺衰关系、进退神、真实随机回放以及所有两轮 Schema 递归校验。无新增运行依赖，未写入真实生辰或用户路径。
- 在临时目录 d 复跑 2.1 紫微命令。再执行 `uv run python -m interfaces.cli chart liuyao --at "2000-01-01 12:00" --lines 977777 --out "$d/lines"`。替换方式和目录分别为 `--numbers 1 1 1 --out "$d/numbers"`、`--method time --out "$d/time"`、`--method coins --out "$d/coins"`、`--lines 887896 --out "$d/replay"`。全部退出 0。逐文件解析 chart.json、读取 chart.md，中文无乱码。报数与指定卦均为乾为天初爻动变天风姤，时间卦地山谦变水山蹇，当次真实随机 887896 水山蹇变艮为山，回放逐爻完全一致。
- 续接时先核查 1.2 数据许可和 1.3 代理连通性。若外部阻塞持续，保留未勾选并优先推进可独立验证的 3.1，勿反复提交相同阻塞记录。

### Phase 3 西方双核心
- RED：注册表、引擎和 CLI 尚无两种西方入口，新增测试先失败。GREEN：`uv run pytest -v` 99 通过。占星按回归黄道地心视位置与月球平均交点，行运可固定 UTC 或使用当前时刻，返照按目标生日附近取最近一次。三处纬度用赤经、赤纬复核 Placidus 昼夜半弧三分，极圈内拒绝无解宫制。
- 临时目录 d，house 分别取 whole、placidus。实测 `uv run interfaces/cli.py chart astrology --solar "2000-01-01 12:00" --zone UTC --latitude 51.4779 --longitude 0 --target-year 2026 --transit-at 2026-05-01T12:00:00Z --house-system "$house" --out "$d/$house"`。JD 2451545.0 UT 太阳、月亮、上升与参考值 280.369°、223.324°、24.266° 的绝对差为 0.0002614°、0.0001089°、0.0001328°。返照发生在 2025-12-31 19:17:25 UTC，未按自然年硬截断。
- spread 分别取 triangle、choice、celtic、relationship。实测 `uv run python -m interfaces.cli chart tarot --spread "$spread" --out "$d/$spread"`，四阵真实抽取 3、5、10、6 张，组内无重复，元素总数正确。另运行两次 `uv run python -m interfaces.cli chart tarot --spread celtic --seed 42 --out "$d/seed$r"`，cmp 核对同种子两份 JSON 与 Markdown 均逐字节一致。全部 CLI 退出 0，UTF-8 无乱码。
- 隐私与许可：仅新增 astronomy-engine 2.1.19（MIT，无传递包），核对 pyproject.toml、uv.lock 和各包许可证元数据（Windows colorama 查对应 PyPI 版本），无 GPL/AGPL 包。样例均为虚拟输入，未提交会话。

### Phase 4 三盘合参与离线报告
- RED：cross 注册、HTML 模块和命令缺失，另确认导出会诊时未校验初诊会绕过门禁。GREEN：`uv run pytest -v` 109 通过。含三线程屏障、异地时刻、年份对齐、双轮严格 Schema、六类报告结构、内容转义及防偷看校验。
- 真实命令均退出 0。以临时目录 d、`cli=(uv run python -m interfaces.cli)`、`birth=(--solar '2000-01-01 12:00' --latitude 39.9 --longitude 116.4 --zone Asia/Shanghai --target-year 2026)` 执行：
  - k 为 bazi、ziwei：`"${cli[@]}" chart "$k" "${birth[@]}" --gender male --out "$d/$k"`。
  - `"${cli[@]}" chart astrology "${birth[@]}" --transit-at 2026-07-01T04:00:00Z --out "$d/astrology"`。
  - `"${cli[@]}" chart liuyao --at "2000-01-01 12:00" --lines 977777 --out "$d/liuyao"`。
  - `"${cli[@]}" chart tarot --spread celtic --seed 42 --out "$d/tarot"`。
  - `"${cli[@]}" cross "${birth[@]}" --gender male --out "$d/cross"`。三盘出生时刻 04:00 UTC，2026 丙午、甲戌大运、戊辰大限。cmp 核对两套文件名内容一致。
  - k 遍历六场景：`"${cli[@]}" render-html "$k" --session "$d/$k"`。实测断网 Chromium，受管理浏览器禁止 file:// 导航，改用 Playwright set_content 直接加载每份生成文件原文。1280 与 375 像素共 12 次验证均通过，无外部请求、脚本报错、横向溢出或乱码，宫位切换、星体高亮、回车恢复、六爻 SVG、勾选均正常。无新增依赖，样例未入库。

### Phase 5 统一入口、宿主服务与安装
- RED：新增命令、外部安装、服务导入及链接和 HTML 转义测试先失败。GREEN：`uv run pytest -v` 113 通过。CLI 支持 chart、consult、cross、render-html，保留旧脚本。会诊双盲认证仅检验独立文件、角色、Schema 及非空，不能证明模型身份。临时安装测试未改动实际全局技能目录。
- 真实宿主集成：从仓库根按 README 导出 PYTHONPATH 与 PYTHONIOENCODING，执行 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest checks -q`，4 通过。官方 MCP 客户端通过 stdio 真实启动服务，列出 7 个工具，逐一调用 6 类排盘并各自生成 HTML。FastAPI TestClient 验证 /health、六类 /chart、输入拦截、一次性凭证及 /consult。实际无 Codex 可执行文件的 SSE 路径返回 round1 → error，双轮成功事件顺序借助测试响应验证，不计真实模型通过。Starlette 对宿主 httpx 发出弃用提示。
- MCP 1.29.0、FastAPI 0.141.1 和 Uvicorn 0.52.1 均为已有宿主提供的可选接口。未加入项目依赖或重新分发服务环境，另装完整 HTTP 栈会引入 MPL-2.0 的 certifi，默认锁定环境仅运行核心与 CLI。服务适配器使用方法及限制见 README。
- 实测 `uv run scripts/install_skill.py --target "$tmp/skill"` 后进入临时目录执行 `uv run skill/interfaces/cli.py cross --solar "2000-01-01 12:00" --latitude 39.9 --longitude 116.4 --zone Asia/Shanghai --gender male --target-year 2026 --out cross`、`uv run skill/interfaces/cli.py render-html cross --session cross`，均为 0，产出三盘文件及离线 HTML。再用独立八字旧脚本与旧会诊 init 同输入比对 JSON，cmp 一致。

### Phase 6 部分验收（未通过发布门禁）
- 6.1 在 c0b0007 上复跑 `uv sync --locked` 和 `uv run pytest -v`，113 passed，0 failed，0 errors。宿主另跑 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest checks -q`，4 passed，1 项客户端弃用提示。
- 6.2 在新的临时目录逐条重跑 Phase 4 所列六场景和六条 render-html 命令。18 个文件均非空、UTF-8 无乱码、JSON 含对应结构、Markdown 有标题，HTML 结构完整。并重新执行断网 Chromium 双宽度 12 次检查，全部通过。
- 6.3 未通过。虚拟 bazi 与 cross 排盘成功，但 `uv run python -m interfaces.cli consult "$k" --stage round1 --session "$d/$k"` 均被缺少独立 gemini_round1.json 的门禁拦截，未生成 Codex 结果。本机无独立主模型接入，Codex 所需 chatgpt.com 仍返回代理 403。禁止代写或伪造主模型响应；需独立主模型与可用网络再执行两组真实命令并复核中文、结构及二轮条件。
- 6.4 在宿主运行 `python3 -m pytest checks/test_services.py -q` 已覆盖 MCP 真实 stdio 进程和工具调用。另以 `python3 -m uvicorn interfaces.web_api:app --host 127.0.0.1 --port "$port" --no-access-log` 动态空闲端口启动，真实 TCP GET /health 和 POST /chart/cross（同 6.2 出生数据）均 200，丙午对齐并干净停止。
- 6.5 全仓 git ls-files 枚举 71 个文件检查 UTF-8、用户目录绝对路径、私钥头与常见令牌格式，未发现命中或已提交会话。核查 pyproject.toml 与 uv.lock 及锁定版本许可证，无 GPL/AGPL。服务宿主的可选依赖边界见 Phase 5，扫描不能证明任意文本无隐私。

### Phase 1.2 全球离线自动查区验收
- 本次获得用户对 ODbL 时区边界数据的单项授权，取代早期的许可待确认记录。仅新增 timezonefinder-data 4.2026.6，无传递依赖。默认按上游格式用标准库读取，宿主有支持多区查询的 timezonefinder 时调用官方引擎。来源、许可、复核代码见 references/timezone_data.md。历史边界由用户指定 IANA 覆盖。
- RED 阶段确认原实现无法在默认安装查区、无法报告重叠区域及输出署名，MCP、Web 原来吞掉了歧义提示。修复后 `uv sync --locked` 和 `uv run pytest -v` 通过，130 passed。单独在 timezonefinder 9.2.0 参考环境跑 `python3 -m pytest tests/test_geo_time.py -q`，23 passed。按参考代码以种子 42 逐点比对 10,000 组全球坐标，含 23 组多时区，候选集合差异为 0。
- 临时目录 d，`args=(--solar "2000-01-01 12:00" --latitude 35.68 --longitude 139.69 --gender male --target-year 2026)`。运行 `uv run scripts/bazi_engine.py "${args[@]}" --out "$d/a.json" --md "$d/a.md"` 与 `uv run scripts/codex_consult.py init "${args[@]}" --session "$d/old"`。cmp 对比两份 JSON 与 Markdown 均一致，注册表 bazi 同输入的数据相同。
- 运行 `uv run scripts/install_skill.py --target "$d/skill"`，进入 d 后执行 `uv run skill/interfaces/cli.py cross "${args[@]}" --out cross` 与 `uv run skill/interfaces/cli.py render-html cross --session cross`。以上命令均退出 0。东京自动识别为 Asia/Tokyo，三盘和旧入口 UTC 均为 03:00。JSON、Markdown、HTML 和安装后的许可文件含正确署名且无乱码。
- `uv run interfaces/cli.py chart bazi --solar '1990-07-01 12:00' --latitude 39.9 --longitude 116.4 --out "$d/dst"` 退出 0，历史夏令时 UTC+9。另以占星输入 43.8、87.6 验证重叠情形，按预期拒绝猜测并列出 Asia/Shanghai 和 Asia/Urumqi，未生成错误盘。
- 复跑 Phase 4 六场景命令，省略 --zone，真实文件及断网 Chromium 两种宽度 12 组检查通过。复跑 Phase 5 宿主 `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest checks -q`，4 passed，1 条客户端弃用提示。MCP 和 Web 均能返回时区候选，无问题文本回显。另复跑 6.4 的 TCP 请求，均 200。
- `uv lock --check` 与 `git diff --cached --check` 通过。74 个跟踪文件按 UTF-8 检查，未检出本机用户路径、会话、常见令牌或私钥头。锁文件仅新增获准的边界数据，无新增 GPL/AGPL。
- 剩余 1.3、6.3、6.6。独立主模型与 Codex 实测仍待完成，最终发布前须重跑全部验收。

### Phase 1.3 会诊目录与失败重试保护（部分验收）
- TDD 先复现 6 个覆盖旧排盘或沿用失败前结果的用例和 2 个结构校验错误回显输入的用例。修复后 `uv run pytest -v` 138 passed。三条排盘入口在写入前检查所有目标，已有会诊时允许原样重放，拒绝把不同排盘写入同一组标准文件。失败重试保留旧结果文件，有错误标记时禁止读取对应旧结果用于比较或报告。
- 沿用 1.2 的东京参数，在新临时目录 d 运行 `uv run scripts/codex_consult.py init "${args[@]}" --session "$d/bazi"` 和 `uv run interfaces/cli.py cross "${args[@]}" --out "$d/cross"`，均退出 0。分别执行 `uv run interfaces/cli.py consult "$k" --session "$d/$k" --stage round1`，两者均在缺少独立主模型初诊时正确拦截，无 Codex 初诊产物。
- 仅在临时八字目录放入故意不符合 Schema 的拒绝测试输入。重跑同一 init 退出 0。改用新日期执行 init、旧 bazi_engine.py 指定 --md 为 chart.md、统一 CLI chart tarot 和 cross 指向原目录均被拒绝，原文件经 sha256sum 复核不变，无部分输出。`uv run scripts/codex_consult.py compare --session "$d/bazi"` 和 `uv run interfaces/cli.py render-html bazi --session "$d/bazi" --include-consult` 均按预期退出 2，无输入内容回显，无报告。以上仅验证拒绝路径。
- 再跑 1.2 所列宿主集成 4 passed、TCP 两项 200、六场景 CLI 及离线双宽度 12 项检查通过。无新增依赖，`uv lock --check` 和 `git diff --cached --check` 通过，75 个跟踪文件隐私模式扫描无命中。
- 真实 `uv run interfaces/cli.py consult cross --session "$d/cross" --mode fast --stage round1 --timeout 25` 在默认沙箱内受 Codex 初始化只读限制，沙箱外重试超时并清理进程树。只生成安全的超时错误文件，未获得模型结果。当前代理对 chatgpt.com 仍返回 403，且无独立主模型初诊，1.3、6.3、6.6 保留未完成。
FINAL E2E: FAIL

### Phase 1.3 / 6.3 / 6.6 本机真实双模型会诊与最终发布门禁验收（Windows）
- 在本机 Windows 环境下同步锁定依赖并复跑全量测试：`uv sync --locked` 与 `uv run pytest -v` 全部通过（138 passed，0 failed，0 errors，含全部 27 项原有八字测试与新增多术数测试）。
- 使用虚拟测试生辰（`--solar "2000-01-01 12:00" --latitude 35.68 --longitude 139.69 --gender male --target-year 2026`，自动离线识别 `Asia/Tokyo`、UTC `03:00`）与虚拟塔罗（`--spread triangle --seed 42`），在仓库外临时目录 `$d` 依次实测三条真实模型链路（独立主模型 Gemini 先独立盲写 `gemini_round1.json` 落盘，随后由本机 `codex-cli 0.172.0` 真实调用 strict JSON Schema 完成推演）：
  1. **快速单模型通道（`--mode fast`）**：`uv run interfaces/cli.py chart tarot --spread triangle --seed 42 --out "$d/tarot_fast"`、`uv run interfaces/cli.py consult tarot --session "$d/tarot_fast" --mode fast --stage round1 --timeout 150` 与 `uv run interfaces/cli.py render-html tarot --session "$d/tarot_fast" --include-consult` 全部退出 0（41s），生成合规中文 `codex_fast.json` 与离线 `report.html`。
  2. **八字全链路双盲会诊（`--mode council --stage run`）**：`uv run interfaces/cli.py chart bazi --solar "2000-01-01 12:00" --latitude 35.68 --longitude 139.69 --gender male --target-year 2026 --out "$d/bazi"` → 独立主模型盲写 `gemini_round1.json` → `uv run interfaces/cli.py consult bazi --session "$d/bazi" --mode council --stage run --timeout 180` → `uv run interfaces/cli.py render-html bazi --session "$d/bazi" --include-consult` 全部退出 0（3m32s）；自动检测 3 项分歧（格局成败、喜用五行、墓库定性）并真实触发 `codex_round2.json` 二轮交叉挑刺复核与含会诊 HTML 渲染。
  3. **跨东西方三盘共振全链路双盲会诊（`cross`：八字 × 紫微 × 西方占星）**：`uv run interfaces/cli.py cross --solar "2000-01-01 12:00" --latitude 35.68 --longitude 139.69 --gender male --target-year 2026 --out "$d/cross"` → 独立主模型盲写 `gemini_round1.json` → `uv run interfaces/cli.py consult cross --session "$d/cross" --mode council --stage run --timeout 180` → `uv run interfaces/cli.py render-html cross --session "$d/cross" --include-consult` 全部退出 0（1m18s）；双方在 `职业 / 目标年` 达成共识，自动检出 1 项分歧（`证据范围：三方 / 紫微与占星`）并真实触发 `codex_round2.json` 交叉质询及含会诊离线 HTML 报告生成。
- 核验三份含会诊 `report.html` 均为有效 UTF-8 离线单文件、零外部 CDN 脚本/样式链接、中文无乱码；复跑 `uv lock --check`、`git diff --cached --check`、全仓隐私路径扫描（0 命中）与 `uv run python scripts/check_progress.py` 返回 `done`。
FINAL E2E: PASS
