# 紫微参考盘来源

使用独立临时目录中的 [iztro 2.7.1](https://github.com/SylarLong/iztro)（MIT）导出数值结果。无需 Node 即可运行 Python 测试。虚拟输入来自以下规则。

- 第 i 组（0 至 23）取公历 1984+i 年、i%12+1 月、i+2 日。追加 2023-03-24、2023-04-10 两组闰月样例。
- 时刻为 2×(i%12) 整点，i%3 为 1 时女，其余男。调用 `astro.bySolar(date, i%12, gender, true, "zh-CN")`。这些是排盘钟表读数，不另加经度修正。
- bureau、body 分别为 fiveElementsClass、earthlyBranchOfBodyPalace。rows 按寅起，列为干支、宫名、decadal.range、majorStars、minorStars、adjectiveStars 中红鸾天喜。每组星曜取星名拼 mutagen（若有），Unicode 升序后以空格分隔。
