# 离线时区边界与许可

时区边界源自 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，由 [Timezone Boundary Builder 2026f](https://github.com/evansiroky/timezone-boundary-builder/releases/tag/2026f) 整理，[timezonefinder-data 4.2026.6](https://pypi.org/project/timezonefinder-data/4.2026.6/) 编译发布。数据库按 [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 提供，见[上游许可全文](https://github.com/jannikmi/timezonefinder/blob/master/packages/timezonefinder-data/DATA_LICENSE)。该许可例外仅适用于时区边界数据。

uv 安装上游原始数据包，仓库和技能目录不复制多边形或另行发布衍生数据库。自动查区的 JSON、Markdown 和 HTML 保留署名及许可地址。公开分享这些报告时请保留数据说明。重新发布数据库或公开使用经修改的数据库时，请查阅 ODbL 的署名、同许可共享和数据提供条款。

## 计算与复核

- 坐标不送往外部服务。默认使用标准库按[格式说明](https://timezonefinder.readthedocs.io/en/latest/data_format.html)读取固定版本的多边形和孔洞，避免引入额外数值计算运行库。宿主已有支持 `timezones_at` 的 [timezonefinder](https://github.com/jannikmi/timezonefinder)（代码 MIT）时优先使用它。
- 现代边界只帮助选择 IANA 名称。历史 UTC 偏移和夏令时由 Python `zoneinfo` 按当地日期查表。请记录排盘的时区和 UTC。遇到边界变迁、无匹配或多重匹配，按原始钟表记录显式指定 `--zone`。例如在新疆，使用北京时间的记录选 `Asia/Shanghai`，使用新疆时间的记录选 `Asia/Urumqi`。
- 升级数据前核对二进制格式、许可及下列差分结果。在仓库根目录，用具备 timezonefinder 9.2.0 和相同版本数据包的独立参考环境运行下列 Python 代码。固定种子仅用于覆盖采样，比较全部候选区。

```python
import random
from timezonefinder import TimezoneFinder
from core.boundary_data import BoundaryIndex

reference, reader, rng = TimezoneFinder(), BoundaryIndex(), random.Random(42)
for _ in range(10_000):
    point = dict(lat=rng.uniform(-90, 90), lng=rng.uniform(-180, 180))
    assert set(reference.timezones_at(**point)) == set(reader.timezones_at(**point)), point
```
