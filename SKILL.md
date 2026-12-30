---
name: bazi-consultation
description: 按需执行八字四柱、紫微斗数、六爻纳甲与梅花易数、西方占星、韦特塔罗、三盘合参与离线报告。支持独立排盘、快速单模型解读及双模型交叉会诊。
---

# 多术数排盘与会诊

以本文件所在目录为 SKILL_DIR。每次排盘使用独立 SESSION_DIR，禁止提交生辰、问题、会诊文件或凭据。先说明排盘事实与文化解释的区别，不以分数定吉凶，不给恐吓性断言。医疗、投资请建议咨询专业人员，心理危机优先引导寻求现实支持和当地紧急服务。

## 路由

执行 `uv run "<SKILL_DIR>/interfaces/cli.py" chart <system> ... --out "<SESSION_DIR>"`。以 help 确认参数。只收集目标体系必需的信息，不能编造时刻、地点、性别或牌面。

| 请求 | system 与输入 | 解读依据 |
|---|---|---|
| 四柱、真太阳时、大运流年 | bazi。公历 --solar、农历 --lunar 或四柱 --pillars 三选一。性别与地点按需补充 | references/classical_framework.md、references/tomb_longevity_shensha.md |
| 紫微、十二宫、四化 | ziwei。公历或农历，--gender male 或 female，闰月加 --leap | references/ziwei_framework.md |
| 六爻、梅花、摇卦 | liuyao。--at 东八区时间；--method coins、--method time、--numbers 或 --lines 四选一 | references/liuyao_framework.md |
| 星盘、宫位、行运 | astrology。--solar 当地时分、--latitude、--longitude，可指定 --zone IANA，可选 --house-system placidus | references/astrology_framework.md |
| 韦特塔罗 | tarot。--spread triangle、choice、celtic 或 relationship，真实问题不指定 seed | references/tarot_framework.md |
| 八字、紫微、占星合参 | 用 cross 代替 chart 和 system 两项。占星的时空参数加 --gender、--target-year | references/cross_framework.md 及三盘各自规范 |

读取 chart.json、chart.md 及 warnings。海外出生给出经纬度。省略 --zone 时离线匹配现代时区，边界变迁、重叠或未匹配时先确认 IANA 时区，重复时刻先确认 fold。自动查区请保留 OpenStreetMap 署名和 ODbL 说明，见 references/timezone_data.md。时间缺失或有临界警报时说明影响。随机排盘复核使用原文件，不重抽。用户仅请求排盘时到此结束。

## 会诊

仅在获准向 Codex 发送排盘和问题后执行，先去除身份信息。命令前缀为 `uv run "<SKILL_DIR>/interfaces/cli.py" consult <system> --session "<SESSION_DIR>"`，合参用 cross。

1. 快速模式追加 `--mode fast`，读取 codex_fast.json，如实说明仅单模型。
2. 深度模式先读体系规范和 schemas 下的双轮 Schema。八字用 round1_diagnosis、round2_critique，其他用 <system>_round1、<system>_round2，后缀均为 .schema.json。主模型独立初诊，按原有约定用 gemini 作为主模型角色标识，将完整非空结果保存为 UTF-8 的 gemini_round1.json。禁止偷看或复制 Codex 结果、伪造第二个模型或声称角色标签能证明模型身份。
3. 追加 `--mode council` 自动执行独立初诊、比较及必要时二轮。仅明确要求强制复核时加 --force-round2。分步恢复可用 --stage round1、compare、round2。核对 comparison.json；有分歧时读取 codex_round2.json，主模型依同一二轮规范反向质询，将自身复核另存 gemini_round2.json。失败时只报告已完成部分和真实原因。
4. 输出中文报告，分列事实、时间口径、开放式核验问题、反例、共识与剩余分歧。八字分别检查日主根气、四墓库、格局救应、调候流通、病药、纳音神煞及大运流年。三盘须单列各自独有证据，不重复计算共享出生信息。

离线报告用 `uv run "<SKILL_DIR>/interfaces/cli.py" render-html <system> --session "<SESSION_DIR>"`。明确要求包含会诊时加 --include-consult。分享 report.html 前复核隐私。原 scripts/bazi_engine.py 和 scripts/codex_consult.py 入口继续可用。

## 像素工作台与报告

仅需本地排盘和导读时，在含 pyproject.toml 和 uv.lock 的仓库根目录用 `uv run --locked --no-dev python -m interfaces.local_app`，浏览器打开 http://127.0.0.1:8000/ 。装好依赖后可追加 uv 的 --offline 选项。该入口不发放会诊凭证，问题仅作为笔记。技能目录可继续用上方 chart 或 cross 加 render-html 生成同样的导读，跳过 consult。

技能安装包同步 assets、interfaces/ui 和角色处理脚本。已有 FastAPI、Uvicorn 和项目依赖的宿主可从技能目录运行 `python3 -m uvicorn interfaces.web_api:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log`。浏览器打开 http://127.0.0.1:8000/ 。深度会诊沿用独立初诊门禁。下载报告会保留当次抽牌或摇卦及已完成的会诊。

将同名透明 PNG 放入 assets/pixel/characters/ 后重新生成报告即可替换看板娘。也可以用 `uv run python scripts/process_pixel_assets.py portrait.png tarot` 处理白底图。可用角色键为六个系统名。缺少 PNG 时自动回退至同名 SVG。离线报告自带换肤与图标，保留自动查区的来源及许可说明。
