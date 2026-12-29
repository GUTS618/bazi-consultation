from core.protocol import EngineRegistry
from core.html_report import render_html
from core.boundary_data import BoundaryIndex
from core.pixel_assets import portrait, _uri
from statistics import median
from timeit import repeat
index=BoundaryIndex()
engine=EngineRegistry().get("cross")
inputs=dict(solar="2000-01-01 12:00",target_year=2026,latitude=39.9,longitude=116.4,gender='male')
packet=engine.compute(**inputs)
for key,fun,n in [
    ('lookup',lambda:index.timezones_at(lat=39.9,lng=116.4),50),
    ('cross',lambda:engine.compute(**inputs),2),
    ('report',lambda:render_html("cross",packet.chart_data),30),
    ('cold_asset',lambda:(_uri.cache_clear(),portrait("cross")),50),
    ('warm_asset',lambda:portrait("cross"),1000)
]:
    print(key,round(median(repeat(fun,repeat=5,number=n))*1e6/n,2),'us',flush=True)
