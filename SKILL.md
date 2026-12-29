---
name: bazi-consultation
description: Use when the user asks for Chinese Bazi fortune-telling (八字算命、四柱批命、排盘、看大运流年或2026丙午年运势), provides a solar/lunar birth date-time or four GanZhi pillars (乾造/坤造/生辰八字), or asks for a joint cross-examination Bazi reading with Codex.
---

# 八字多维双模型交叉会诊技能（Bazi Dual-Model Consultation）

将确定性天文排盘脚本与 **当前主模型 + `codex-cli` 双盲初诊及分歧交叉挑刺**结合，把八字作为多维耦合系统推演。所有历法干支、藏干十神、十二长生、四墓库、神煞空亡与三层刑害克破冲合关系均以脚本产出为准。

脚本根目录：本 `SKILL.md` 所在目录（记为 `<SKILL_DIR>`，默认 `~/.agents/skills/bazi-consultation`）。

## 会诊四步执行规程（SOP）

### Step 1：确定性排盘建档（`init`）

创建独立会话临时目录 `<SESSION_DIR>`，根据用户提供的生辰格式（`--solar` 公历、`--lunar` 农历及可选 `--leap`、或 `--pillars` 四柱直输）运行排盘初始化：

```powershell
$env:PYTHONIOENCODING = "utf-8"
uv run "<SKILL_DIR>/scripts/codex_consult.py" init `
  --session "<SESSION_DIR>" `
  --solar "YYYY-MM-DD HH:MM" `
  --gender male `
  --city "出生地城市" `
  --question "用户求测事项"
```

- 读取 `<SESSION_DIR>/chart.md` 与 `<SESSION_DIR>/chart.json`。
- 若用户未提供性别且求测大运，可在报告中先完成原局与当年流年（默认 2026 丙午年）全维会诊并提醒补充性别，或在明显缺少关键生辰参数时先向用户确认。
- **完成判准**：`<SESSION_DIR>/chart.json` 与 `<SESSION_DIR>/chart.md` 已落盘且已完整通读其中的 `warnings`、四墓库、十二长生双轨、神煞与三层关系矩阵。

### Step 2：真双盲独立初诊（`round1` + 防偷看落盘）

1. 通读典籍合参准则与结构规范：
   - [classical_framework.md](./references/classical_framework.md)（《渊海子平/子平真诠》《滴天髓》《神峰通考》《三命通会》及 2026 丙午流年专法）
   - [tomb_longevity_shensha.md](./references/tomb_longevity_shensha.md)（四墓库开闭入墓、十二长生双轨、神煞空亡随喜忌转化法则）
   - [round1_diagnosis.schema.json](./schemas/round1_diagnosis.schema.json)
2. 后台启动 Codex 独立盲测：
   ```powershell
   $env:PYTHONIOENCODING = "utf-8"
   uv run "<SKILL_DIR>/scripts/codex_consult.py" round1 --session "<SESSION_DIR>" --timeout 180
   ```
3. **主模型独立盲写落盘**：在读取 `codex_round1.json` **之前**，你必须依据 `chart.json` 与两份典籍准则独立完成全部六大维度推演（`model_role` 设为 `"gemini"`），将严格符合 `round1_diagnosis.schema.json` 的 JSON 写入 `<SESSION_DIR>/gemini_round1.json`。
- **完成判准**：`gemini_round1.json` 已先于读取 Codex 结果写入磁盘，且后台 `codex_consult.py round1` 已成功产出 `codex_round1.json`（若 Codex 鉴权或网络报错，读取 `.error.json` 如实向用户报告错误原因，同时保留确定性排盘与我方完整推演）。

### Step 3：四轴分歧比对与二次交叉挑刺（`compare` & 按需 `round2`）

1. 执行自动门禁校验与分歧检测（若用户明确要求深度辩论则追加 `--force-round2`）：
   ```powershell
   $env:PYTHONIOENCODING = "utf-8"
   uv run "<SKILL_DIR>/scripts/codex_consult.py" compare --session "<SESSION_DIR>"
   ```
2. 读取 `<SESSION_DIR>/comparison.json` 与 `<SESSION_DIR>/codex_round1.json`。
3. 当 `comparison.json` 中 `"needs_round2": true` 时（格局定性、喜忌五行、四墓库定性、重点流年评级任一存在分歧）：
   - 执行二次交叉挑刺：
     ```powershell
     $env:PYTHONIOENCODING = "utf-8"
     uv run "<SKILL_DIR>/scripts/codex_consult.py" round2 --session "<SESSION_DIR>" --timeout 180
     ```
   - 读取 `<SESSION_DIR>/codex_round2.json`，同时以同等严苛标准复核 Codex 首轮推演是否漏看刑害克破冲合、墓库闭锁、调候急务或真假病药，以排盘客观证据裁定采纳或反驳。
- **完成判准**：`comparison.json` 已生成；凡 `needs_round2` 为真时，`codex_round2.json` 已生成且双方分歧证据链已完成逐条核验。

### Step 4：输出《八字多维双模型交叉会诊书》

整合确定性排盘与双模型会诊记录，按以下五个完整章节向用户输出简体中文深度批命书：

1. **一、命盘全息档案与临界校验**：呈现四柱干支、真太阳时换算与临界提示、节气司权、胎元命宫身宫、藏干十神、十二长生双轨表、四墓库状态、神煞空亡及原局/大运/2026 丙午流年三层刑害克破冲合关键关系。
2. **二、前事与性格验盘锚点**：列出双方提炼的 2～3 条命主心性底色、六亲宫位或过往关键阶段应事特征，方便命主反向验证喜用准度。
3. **三、五维命理典籍深度合参**：逐维展开①十二长生双轨与四墓库开闭入墓、②子平格局成败与相神救应、③《滴天髓》气势源流通关与寒暖调候、④《神峰通考》病药真假与盖头截脚动静、⑤《三命通会》纳音日时与神煞空亡喜忌同参。
4. **四、我与 Codex 双模型会诊交锋实录**：透明展示双方高度一致的铁断、首轮分歧焦点、二轮交叉挑刺后的证据取舍与终审定论（若属古法流派固有分歧则并列给出各自应事条件）。
5. **五、大运全局与重点流年（2026 丙午年）详批**：剖析当前十年大运基调，拆解 2026 丙午年干支引动各宫十神之总纲，分项给出事业、财运、感情婚姻、身心健康与关键流月节律的趋避建议。
