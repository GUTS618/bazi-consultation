"""Rider-Waite-Smith spreads, with independent orientation draws."""
from collections import Counter
import random
import secrets

from core.protocol import ChartPacket, ReferenceEngine

# Ordered by RWS number. Meanings are reading prompts, not predictions.
MAJOR = [
    ("愚人", "风", "以好奇心踏上新旅程", "冒进或迟迟不敢迈步"),
    ("魔术师", "风", "集中资源把想法落地", "分心或夸大掌控力"),
    ("女祭司", "水", "安静观察未明说的线索", "忽略直觉或过度猜测"),
    ("皇后", "土", "滋养创造力和关系", "过度照顾而忽视自身"),
    ("皇帝", "火", "建立边界与稳定秩序", "控制僵化或缺乏担当"),
    ("教皇", "土", "从老师和传统中学习", "反思不合时宜的规范"),
    ("恋人", "风", "依共同价值作出选择", "价值分歧有待协商"),
    ("战车", "水", "协调冲突方向并前进", "用力过猛或目标不清"),
    ("力量", "火", "以耐心温和面对冲动", "自我怀疑或勉强支撑"),
    ("隐士", "土", "独处梳理内在判断", "孤立或回避外部反馈"),
    ("命运之轮", "火", "留意周期转折的机会", "抗拒变化或重复旧习"),
    ("正义", "风", "核查事实并承担责任", "偏见或标准不一"),
    ("倒吊人", "水", "暂停以转换观察角度", "停滞或不必要的牺牲"),
    ("死神", "水", "告别旧阶段迎接转型", "难以放下过时模式"),
    ("节制", "火", "协调节奏并整合差异", "投入失衡需要调整"),
    ("恶魔", "土", "辨认依赖和自限习惯", "尝试松开束缚并重建自主"),
    ("高塔", "火", "重新审视不稳固的假设", "回避必要改变或缓慢修复"),
    ("星星", "风", "恢复希望与长远方向", "信心不足需要小步验证"),
    ("月亮", "水", "在模糊处留意情绪投射", "迷雾渐散仍需核实"),
    ("太阳", "火", "坦率表达并共享喜悦", "期待过高或忽略小成果"),
    ("审判", "火", "回顾经验并回应新方向", "自我批评妨碍复盘"),
    ("世界", "土", "完成阶段并整合经验", "尚有细节需要收尾"),
]
RANKS = "王牌 二 三 四 五 六 七 八 九 十 侍从 骑士 王后 国王".split()
MINOR = {
    "权杖": ("火", [
        ("灵感点燃行动", "冲劲尚未找到出口"), ("规划下一步探索", "畏惧离开熟悉范围"),
        ("拓展视野并等待反馈", "外部协作延迟"), ("庆祝稳定的里程碑", "归属感需要重建"),
        ("在切磋中调整策略", "回避冲突或内耗"), ("成果获得认可", "过度依赖外界肯定"),
        ("坚持立场维护边界", "防御过度或疲于应对"), ("消息汇集行动加速", "节奏失配沟通受阻"),
        ("保存韧性守住进度", "过度戒备需要休整"), ("承担责任推进收尾", "负荷过重宜分工"),
        ("好奇试验新项目", "热情短暂缺乏计划"), ("果断探索新领域", "急躁导致反复转向"),
        ("自信感染周围的人", "比较心理压过创造力"), ("统筹愿景带领行动", "强势催促忽略反馈"),
    ]),
    "圣杯": ("水", [
        ("向新的感受敞开", "情绪积压需要照顾"), ("互惠交流建立连接", "期待或付出不对称"),
        ("在友谊中分享支持", "圈层压力干扰交流"), ("留白辨认真实需求", "重新留意眼前机会"),
        ("承认遗憾看见余地", "逐渐接纳并恢复联系"), ("从旧日经验得到温暖", "怀旧妨碍当下选择"),
        ("想象并比较多种可能", "收窄选项核对现实"), ("离开不再满足的状态", "犹疑或回避告别"),
        ("享受个人满足", "外在满足未触及需求"), ("共享归属与情感支持", "理想图景与现实有差距"),
        ("接纳柔软的新感受", "敏感令表达退缩"), ("主动传达情意和创意", "理想化承诺需要核对"),
        ("体察情绪温柔回应", "共情过度模糊边界"), ("稳定情绪兼顾他人", "压抑感受妨碍沟通"),
    ]),
    "宝剑": ("风", [
        ("澄清关键事实", "信息混杂需要复核"), ("暂缓决定平衡分歧", "僵持已难持续"),
        ("承认失落与分歧", "开始修复受伤感受"), ("休息并整理思路", "难以放松或准备复出"),
        ("衡量争胜的代价", "尝试和解或仍有芥蒂"), ("带着经验平稳过渡", "旧问题拖慢转变"),
        ("审慎制定独立策略", "隐瞒成本需要正视"), ("识别限制性信念", "重获选择空间"),
        ("辨认反复担忧的来源", "寻找支持缓解压力"), ("结束耗损性的局面", "逐步恢复或不愿收尾"),
        ("好问并搜集证据", "未经核实便传播"), ("快速分析直接推进", "言行仓促忽略后果"),
        ("清晰表达独立判断", "过度挑剔阻碍理解"), ("理性决策明确标准", "执着权威忽略情境"),
    ]),
    "星币": ("土", [
        ("把握可实践的新资源", "条件尚未落实"), ("灵活分配时间资源", "多线并进超出负担"),
        ("协作打磨专业技能", "分工与标准不清"), ("稳健管理现有资源", "过度防守或难以节制"),
        ("在困难中寻找支持", "逐步改善资源处境"), ("公平分享与接受帮助", "交换条件失衡"),
        ("评估长期投入的进展", "耐心耗尽需重估方向"), ("专注练习精进技艺", "重复劳动偏离目标"),
        ("享受自立带来的成果", "外在体面掩盖依赖"), ("关注长期传承与保障", "家庭资源规划存分歧"),
        ("踏实学习新技能", "想法缺少实际练习"), ("按计划稳步执行", "惯性拖慢必要调整"),
        ("务实照料生活所需", "照料责任挤压自身空间"), ("成熟管理长期资源", "以占有代替安全感"),
    ]),
}
DECK = tuple(
    [dict(name=name, suit="大阿卡纳", number=i, element=element, upright=up, reversed=rev)
     for i, (name, element, up, rev) in enumerate(MAJOR)]
    + [dict(name=suit + rank, suit=suit, number=i, element=element, upright=up, reversed=rev)
       for suit, (element, meanings) in MINOR.items()
       for i, (rank, (up, rev)) in enumerate(zip(RANKS, meanings, strict=True), 1)]
)
SPREADS = {
    "triangle": ("圣三角", [("过去", 1), ("现在", 3), ("可能走向", 2)]),
    "choice": ("二选一", [("现状", 3), ("方案甲过程", 1), ("方案乙过程", 1),
                         ("方案甲走向", 2), ("方案乙走向", 2)]),
    "celtic": ("凯尔特十字", [("核心", 3), ("挑战", 3), ("基础", 2), ("过去", 1),
                              ("目标", 2), ("近期", 2), ("自身", 2), ("环境", 1),
                              ("期待与顾虑", 1), ("可能走向", 3)]),
    "relationship": ("关系牌阵", [("自己", 2), ("对方视角假设", 2), ("互动", 3),
                                  ("支持", 1), ("挑战", 1), ("下一步", 2)]),
}


def _resonance(cards):
    return [[{
        "same_number": i != j and a["number"] == b["number"],
        "both_major": i != j and a["suit"] == b["suit"] == "大阿卡纳",
    } for j, b in enumerate(cards)] for i, a in enumerate(cards)]


def _render(data):
    lines = [f"# 韦特塔罗 · {data['spread']}", "", data["input"]["question"] or "",
             *data["warnings"], "", "|牌位|权重|牌名|方向|元素|牌义|", "|---|---|---|---|---|---|"]
    for c in data["cards"]:
        face = "正位" if c["orientation"] == "upright" else "逆位"
        lines.append(f"|{c['position']}|{c['weight']}|{c['name']}|{face}|{c['element']}|{c['meaning']}|")
    lines += ["", "四元素张数：" + "、".join(f"{k} {v}" for k, v in data["elements"].items()),
              "缺席元素：" + ("、".join(data["missing"]) or "无")]
    for field, label in (("same_number", "同序号"), ("both_major", "大牌共现")):
        pairs = [f"{i+1}与{j+1}" for i, row in enumerate(data["resonance"])
                 for j, val in enumerate(row) if i < j and val[field]]
        lines.append(label + "牌位：" + ("、".join(pairs) or "无"))
    lines.append("\n牌位权重仅用于讨论顺序。医疗、投资与心理危机请寻求专业支持。")
    return "\n".join(lines)


class TarotEngine(ReferenceEngine):
    system = "tarot"
    comparison_fields = {"focus_position": "核心牌位", "focus_element": "元素", "focus_arcana": "大小牌"}

    def compute(self, *, spread="triangle", seed=None, question=None):
        if spread not in SPREADS:
            raise ValueError("未知牌阵")
        title, positions = SPREADS[spread]
        randbelow = secrets.randbelow if seed is None else random.Random(seed).randrange
        deck = list(DECK)
        for i in range(len(deck) - 1, 0, -1):
            j = randbelow(i + 1)
            deck[i], deck[j] = deck[j], deck[i]
        cards = []
        for card, (position, weight) in zip(deck, positions):
            orientation = ("upright", "reversed")[randbelow(2)]
            cards.append(dict(card, position=position, weight=weight,
                              orientation=orientation, meaning=card[orientation]))
        counts = Counter(c["element"] for c in cards)
        meta = dict(spread=spread, seed=seed, question=question)
        warnings = ["测试复现模式：使用指定种子。"] if seed is not None else []
        data = dict(input=meta, cards=cards, spread=title, warnings=warnings,
                    elements={k: counts[k] for k in "火水风土"},
                    missing=[k for k in "火水风土" if not counts[k]],
                    dominant=[k for k in "火水风土" if counts[k] == max(counts.values())],
                    resonance=_resonance(cards))
        return ChartPacket(self.system, meta, warnings, data, _render(data))
