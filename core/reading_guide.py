"""Explain where to look in a calculated chart without inferring outcomes."""


def reading_guide(system: str, data: dict) -> list[str]:
    if system == "bazi":
        pillars = data["structure"]["pillar_details"]
        day, month = pillars["day"], pillars["month"]
        return [
            f"日主为{day['stem']}{day['stem_wuxing']}，取自日柱「{day['pillar']}」的第一个字。"
            f"月柱「{month['pillar']}」的地支{month['branch']}是月令，用来观察出生时的节令背景。",
            f"月干{month['stem']}对应{month['stem_ten_god']}。十神描述各干与日主的五行和阴阳关系，"
            "单看一个名称无法判断吉凶。",
        ]
    if system == "ziwei":
        palace = next(p for p in data["palaces"] if p["name"] == "命宫")
        stars = "主星为" + "、".join(palace["major"]) if palace["major"] else "本宫没有主星"
        return [
            f"命宫在{data['soul']}，{stars}。身宫在{data['body']}，可在方盘中按地支定位。",
            f"先看命宫，再对照地支为{palace['opposite']}的对宫。点击宫位可查看飞化落点，"
            "把本宫坐守的星曜和飞入其他宫位的关系分开读。",
        ]
    if system == "liuyao":
        changes = [f"第{r['position']}爻由{r['pillar']}变为{r['changed_pillar']}"
                   for r in data["lines"] if r["moving"]]
        return [
            f"从下往上数，最下方是初爻。本卦为{data['original']['name']}，"
            + (f"动爻阴阳翻转后得到{data['changed']['name']}。" if changes else "没有动爻，本卦与变卦相同。"),
            "、".join(changes) + "。" if changes else "可对照表中的世爻与应爻，分别观察自身与所问对象。",
        ]
    if system == "astrology":
        points = data["points"]
        positions = "，".join(f"{name}在{points[name]['sign']}座第{points[name]['house']}宫"
                              for name in ("太阳", "月亮"))
        return [
            f"{positions}，上升点在{points['ASC']['sign']}座。",
            "星座标示黄道上的位置，宫位依出生时刻和地点划分。点击太阳或月亮，"
            "可单看与它相连的相位线。若出生时间有误，先复核上升点和宫位。",
        ]
    if system == "tarot":
        first, second = data["cards"][:2]
        return [
            f"「{c['position']}」抽到{c['name']}，对应提示是「{c['meaning']}」。"
            for c in (first, second)
        ] + ["对照这两个牌位，各写下一个符合提示的经历和一个反例，再考虑哪些行动值得尝试。"]
    if system == "cross":
        a = data["alignment"]
        notes = [
            f"以 {a['year']} 年为索引，八字流年为{a['bazi_year']}，紫微流年为{a['ziwei_year']}。"
            "两者使用不同换年界线，相同的干支不能当作两份独立证据。"
        ]
        for name, label in (("bazi", "八字"), ("ziwei", "紫微"), ("astrology", "占星")):
            notes.append(label + "　" + reading_guide(name, data["charts"][name])[0])
        return notes
    raise ValueError("未知排盘体系")
