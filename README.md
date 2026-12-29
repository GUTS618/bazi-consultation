# Bazi Consultation — 八字多维确定性排盘与双模型交叉会诊系统

> **把八字当作多维耦合系统来推演，拒绝排盘幻觉与单维片面断命。**

本项目是一套本地可运行的 **中国传统四柱八字确定性排盘引擎（Python CLI）** + **双模型（主 AI Agent + OpenAI `codex-cli`）真双盲初诊与分歧交叉挑刺 Agent Skill**。

它先通过确定性天文历法与规则脚本把历法干支、真太阳时、十二长生双轨、四墓库开闭、神煞空亡以及原局/大运/流年三层刑害克破冲合矩阵 100% 精确算死；再让两个异构大模型在严格防偷看机制下独立推演、自动比对分歧并开展第二轮交叉质询，最终汇总输出结构化的《八字多维双模型交叉会诊书》。

---

## 核心特性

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

```text
bazi-consultation/
├── SKILL.md                          # Agent Skill 主入口（四步会诊 SOP 与报告模板）
├── pyproject.toml                    # Python 3.12+ 依赖与 pytest 配置
├── scripts/
│   ├── solar_time.py                 # 中国城市经度表、均时差真太阳时与临界预警
│   ├── bazi_relations.py             # 十二长生双轨、四墓库、三层刑冲破害合、30+神煞
│   ├── bazi_engine.py                # 确定性排盘主引擎 CLI（PEP 723 独立可运行）
│   ├── codex_consult.py              # Codex 非交互调度器（init/round1/compare/round2）
│   └── install_skill.py              # 一键同步安装至 ~/.agents/skills/bazi-consultation/
├── schemas/
│   ├── round1_diagnosis.schema.json  # 首轮双盲初诊严格 JSON Schema
│   └── round2_critique.schema.json   # 二轮交叉质询严格 JSON Schema
├── references/
│   ├── classical_framework.md        # 子平、滴天髓、神峰通考、三命通会合参纲要
│   └── tomb_longevity_shensha.md     # 四墓库、十二长生双轨与神煞喜忌实务手册
└── tests/                            # 27 项自动化单元测试与集成测试
```

---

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

单模型快速模式可在 init 后加 `round1 --mode fast --session ./sessions/demo`，只生成 `codex_fast.json`，不进入双盲比较。每次会诊使用独立新目录。两种模式都会向 Codex 提交问题和排盘内容，请先取得授权并去除身份信息。医疗、投资或心理危机请寻求相应专业支持。

### 4. 运行自动化测试

```bash
uv run pytest -v
```

---

## 免责声明

本项目为中国传统命理典籍与天文历法排盘的工程化研究与文化交流工具，所有推演与分析均属传统术数取象参考，不构成医疗、法律或投资决策建议。

## License

MIT License — 详见 [LICENSE](./LICENSE)。

### 插件与时区

```python
from datetime import datetime
from core.protocol import EngineRegistry
from core.geo_time import resolve_time

chart = EngineRegistry().get("bazi").compute(solar="2000-01-01 12:00", city="北京")
time = resolve_time(datetime(2000, 1, 1, 12), 35.68, 139.69, zone="Asia/Tokyo")
print(chart.chart_data["pillars"], time.utc, time.true_solar)
```

传入当地钟表时间、纬度、东正西负经度和 IANA 时区。重复时刻用 fold=0/1 选第一次或第二次，跳时形成的空档会报错。UTC 为带时区的时刻，真太阳时为无时区钟表读数，均时差沿用原近似公式。原八字 CLI 的经度参数仍按东八区处理。

若运行环境已另行配置 timezonefinder，可省略 zone 使用坐标查区。该项目的[边界数据](https://github.com/jannikmi/timezonefinder)受 ODbL 约束，默认安装不包含它。现代边界可能不适用于历史出生地，遇到变更请显式指定当时的时区。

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
