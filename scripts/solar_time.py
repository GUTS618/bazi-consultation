from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta

# UTC+8 标准经线为东经 120.0 度；下表收录中国各省级行政区主要城市及同处 UTC+8 时区常用城市经度
CITY_LONGITUDES: dict[str, float] = {
    # 直辖市与港澳台
    "北京": 116.41, "上海": 121.47, "天津": 117.20, "重庆": 106.55,
    "香港": 114.17, "澳门": 113.54, "台北": 121.56, "新北": 121.47,
    "台中": 120.68, "台南": 120.23, "高雄": 120.30, "新竹": 120.97,
    # 华北
    "石家庄": 114.51, "唐山": 118.18, "秦皇岛": 119.60, "邯郸": 114.54,
    "保定": 115.46, "张家口": 114.88, "承德": 117.96, "沧州": 116.84,
    "廊坊": 116.68, "衡水": 115.67, "太原": 112.55, "大同": 113.30,
    "长治": 113.12, "晋城": 112.85, "临汾": 111.52, "运城": 111.01,
    "呼和浩特": 111.75, "包头": 109.84, "赤峰": 118.89, "通辽": 122.24,
    "鄂尔多斯": 109.78, "呼伦贝尔": 119.77,
    # 东北
    "沈阳": 123.43, "大连": 121.61, "鞍山": 122.99, "抚顺": 123.96,
    "锦州": 121.13, "营口": 122.24, "长春": 125.32, "吉林": 126.55,
    "延吉": 129.51, "哈尔滨": 126.54, "齐齐哈尔": 123.92, "牡丹江": 129.63,
    "佳木斯": 130.32, "大庆": 125.10,
    # 华东
    "南京": 118.80, "无锡": 120.31, "徐州": 117.28, "常州": 119.97,
    "苏州": 120.59, "南通": 120.89, "连云港": 119.22, "淮安": 119.02,
    "盐城": 120.16, "扬州": 119.41, "镇江": 119.43, "泰州": 119.92,
    "宿迁": 118.28, "杭州": 120.16, "宁波": 121.55, "温州": 120.70,
    "嘉兴": 120.76, "湖州": 120.09, "绍兴": 120.58, "金华": 119.65,
    "衢州": 118.86, "舟山": 122.21, "台州": 121.42, "丽水": 119.92,
    "合肥": 117.23, "芜湖": 118.43, "蚌埠": 117.39, "马鞍山": 118.51,
    "安庆": 117.06, "黄山": 118.34, "阜阳": 115.81, "福州": 119.30,
    "厦门": 118.09, "莆田": 119.01, "三明": 117.64, "泉州": 118.68,
    "漳州": 117.65, "南平": 118.18, "龙岩": 117.02, "宁德": 119.55,
    "南昌": 115.86, "景德镇": 117.18, "九江": 116.00, "赣州": 114.93,
    "吉安": 114.99, "宜春": 114.42, "上饶": 117.94, "济南": 117.12,
    "青岛": 120.38, "淄博": 118.05, "枣庄": 117.32, "东营": 118.67,
    "烟台": 121.45, "潍坊": 119.16, "济宁": 116.59, "泰安": 117.09,
    "威海": 122.12, "日照": 119.53, "临沂": 118.36, "德州": 116.36,
    "聊城": 115.99, "滨州": 117.97, "菏泽": 115.48,
    # 华中
    "郑州": 113.63, "开封": 114.31, "洛阳": 112.45, "平顶山": 113.19,
    "安阳": 114.39, "新乡": 113.93, "焦作": 113.24, "许昌": 113.85,
    "南阳": 112.53, "商丘": 115.66, "信阳": 114.09, "周口": 114.70,
    "驻马店": 114.02, "武汉": 114.31, "黄石": 115.04, "十堰": 110.80,
    "宜昌": 111.29, "襄阳": 112.12, "荆门": 112.20, "荆州": 112.24,
    "黄冈": 114.87, "恩施": 109.49, "长沙": 112.94, "株洲": 113.13,
    "湘潭": 112.94, "衡阳": 112.57, "邵阳": 111.47, "岳阳": 113.13,
    "常德": 111.70, "张家界": 110.48, "郴州": 113.01, "永州": 111.61,
    "怀化": 110.00,
    # 华南
    "广州": 113.26, "韶关": 113.60, "深圳": 114.06, "珠海": 113.58,
    "汕头": 116.68, "佛山": 113.12, "江门": 113.08, "湛江": 110.36,
    "茂名": 110.93, "肇庆": 112.47, "惠州": 114.42, "梅州": 116.12,
    "东莞": 113.75, "中山": 113.39, "潮州": 116.62, "揭阳": 116.37,
    "南宁": 108.37, "柳州": 109.42, "桂林": 110.29, "梧州": 111.28,
    "北海": 109.12, "玉林": 110.18, "百色": 106.62, "海口": 110.20,
    "三亚": 109.51,
    # 西南
    "成都": 104.06, "自贡": 104.77, "攀枝花": 101.72, "泸州": 105.44,
    "德阳": 104.40, "绵阳": 104.68, "广元": 105.84, "遂宁": 105.59,
    "内江": 105.06, "乐山": 103.77, "南充": 106.11, "宜宾": 104.64,
    "达州": 107.47, "西昌": 102.26, "贵阳": 106.63, "六盘水": 104.83,
    "遵义": 106.93, "毕节": 105.29, "昆明": 102.83, "曲靖": 103.80,
    "玉溪": 102.55, "保山": 99.16, "丽江": 100.23, "大理": 100.27,
    "西双版纳": 100.80, "拉萨": 91.12, "日喀则": 88.88, "林芝": 94.36,
    # 西北
    "西安": 108.94, "宝鸡": 107.24, "咸阳": 108.71, "渭南": 109.51,
    "延安": 109.49, "汉中": 107.02, "榆林": 109.73, "兰州": 103.83,
    "天水": 105.72, "酒泉": 98.49, "敦煌": 94.66, "张掖": 100.45,
    "西宁": 101.78, "格尔木": 94.90, "银川": 106.23, "乌鲁木齐": 87.62,
    "克拉玛依": 84.89, "吐鲁番": 89.19, "哈密": 93.51, "伊宁": 81.33,
    "喀什": 75.99, "和田": 79.92, "阿克苏": 80.26, "库尔勒": 86.17,
    # 同属 UTC+8 常用海外城市
    "新加坡": 103.82, "吉隆坡": 101.69, "马尼拉": 120.98, "珀斯": 115.86,
}

_PROVINCE_PREFIX_RE = re.compile(
    r"^(?:中国)?(?:新疆维吾尔自治区|广西壮族自治区|内蒙古自治区|宁夏回族自治区|西藏自治区|"
    r"香港特别行政区|澳门特别行政区|"
    r"黑龙江省?|吉林省|辽宁省?|河北省?|山西省?|陕西省?|甘肃省?|青海省?|山东省?|"
    r"河南省?|江苏省?|浙江省?|安徽省?|福建省?|江西省?|湖北省?|湖南省?|广东省?|"
    r"海南省?|四川省?|贵州省?|云南省?|台湾省?|新疆|广西|内蒙古|宁夏|西藏)"
)
_ADMIN_SUFFIX_RE = re.compile(r"(?:特别行政区|自治州|地区|市|区|县)$")


@dataclass
class SolarTimeResult:
    raw_dt: datetime
    true_solar_dt: datetime
    longitude: float | None
    city_matched: str | None
    mean_offset_minutes: float
    eot_minutes: float
    total_offset_minutes: float
    in_zi_transition: bool
    near_shichen_boundary: bool
    warnings: list[str] = field(default_factory=list)


def resolve_longitude(
    city: str | None, longitude: float | None
) -> tuple[float | None, str | None]:
    if longitude is not None:
        if not -180.0 <= longitude <= 180.0:
            raise ValueError(f"经度超出合法范围 [-180, 180]: {longitude}")
        return float(longitude), None

    if city is None or not city.strip():
        return None, None

    cleaned = city.strip()
    if cleaned in CITY_LONGITUDES:
        return CITY_LONGITUDES[cleaned], cleaned

    stripped = _PROVINCE_PREFIX_RE.sub("", cleaned).strip()
    stripped_no_suffix = _ADMIN_SUFFIX_RE.sub("", stripped).strip()

    for candidate in (stripped, stripped_no_suffix):
        if candidate and candidate in CITY_LONGITUDES:
            return CITY_LONGITUDES[candidate], candidate

    for known_city, lon in CITY_LONGITUDES.items():
        if stripped and known_city in stripped:
            return lon, known_city

    raise ValueError(
        f"未找到城市“{city}”的内置经度，请改传精确经度参数 --longitude <东经度数>。"
    )


def equation_of_time_minutes(dt: datetime) -> float:
    """天文均时差近似公式（单位：分钟，精度约 ±0.5 分钟）。"""
    day_of_year = dt.timetuple().tm_yday + (
        dt.hour + dt.minute / 60.0 + dt.second / 3600.0
    ) / 24.0
    b_rad = math.radians(360.0 * (day_of_year - 81.0) / 364.0)
    return (
        9.87 * math.sin(2.0 * b_rad)
        - 7.53 * math.cos(b_rad)
        - 1.5 * math.sin(b_rad)
    )


def _minutes_to_nearest_shichen_boundary(dt: datetime) -> tuple[float, str]:
    """返回距离最近时辰交界（奇数整点及 00:00 早晚子分界）的分钟数及交界标签。"""
    total_min = dt.hour * 60.0 + dt.minute + dt.second / 60.0
    boundaries = [
        (0.0, "00:00(早晚子时分界)"),
        (60.0, "01:00(子丑交界)"),
        (180.0, "03:00(丑寅交界)"),
        (300.0, "05:00(寅卯交界)"),
        (420.0, "07:00(卯辰交界)"),
        (540.0, "09:00(辰巳交界)"),
        (660.0, "11:00(巳午交界)"),
        (780.0, "13:00(午未交界)"),
        (900.0, "15:00(未申交界)"),
        (1020.0, "17:00(申酉交界)"),
        (1140.0, "19:00(酉戌交界)"),
        (1260.0, "21:00(戌亥交界)"),
        (1380.0, "23:00(亥子交界)"),
        (1440.0, "24:00(早晚子时分界)"),
    ]
    best_dist, best_label = min(
        ((abs(total_min - b_min), label) for b_min, label in boundaries),
        key=lambda item: item[0],
    )
    return best_dist, best_label


def compute_true_solar_time(
    raw_dt: datetime,
    city: str | None = None,
    longitude: float | None = None,
    *,
    utc: datetime | None = None,
) -> SolarTimeResult:
    lon, matched_city = resolve_longitude(city, longitude)
    warnings: list[str] = []

    if lon is None:
        true_dt = raw_dt
        mean_offset = 0.0
        eot = 0.0
        total_offset = 0.0
        warnings.append(
            "未提供出生地城市或经度，当前按标准北京时间（120.0°E）排盘；若生于中西部或时辰交界，建议补充出生地校正真太阳时。"
        )
    else:
        if utc is None:
            mean_offset = (lon - 120.0) * 4.0
            eot = equation_of_time_minutes(raw_dt)
        else:
            mean_offset = lon * 4 + (utc.replace(tzinfo=None) - raw_dt).total_seconds() / 60
            eot = equation_of_time_minutes(utc)
        total_offset = mean_offset + eot
        true_dt = raw_dt + timedelta(minutes=total_offset)
        if raw_dt.date() != true_dt.date():
            warnings.append(
                f"真太阳时换算后日期发生跨日偏移：{raw_dt.strftime('%Y-%m-%d %H:%M')} -> {true_dt.strftime('%Y-%m-%d %H:%M')}。"
            )

    in_zi_transition = (
        true_dt.hour == 23
        or (true_dt.hour == 0 and true_dt.minute < 10)
        or (true_dt.hour == 22 and true_dt.minute >= 50)
    )
    if in_zi_transition:
        warnings.append(
            f"真太阳时（{true_dt.strftime('%H:%M')}）处于子时或早晚子时敏感区间（23:00-00:00），晚子时换日与否会影响日柱与时柱，已附备选口径供验盘核对。"
        )

    dist_min, boundary_label = _minutes_to_nearest_shichen_boundary(true_dt)
    near_shichen_boundary = dist_min <= 10.0
    if near_shichen_boundary:
        warnings.append(
            f"真太阳时距离时辰交界【{boundary_label}】仅 {dist_min:.1f} 分钟，若出生钟表时间存在误差需结合前事验盘确认时柱。"
        )

    return SolarTimeResult(
        raw_dt=raw_dt,
        true_solar_dt=true_dt,
        longitude=lon,
        city_matched=matched_city,
        mean_offset_minutes=round(mean_offset, 2),
        eot_minutes=round(eot, 2),
        total_offset_minutes=round(total_offset, 2),
        in_zi_transition=in_zi_transition,
        near_shichen_boundary=near_shichen_boundary,
        warnings=warnings,
    )
