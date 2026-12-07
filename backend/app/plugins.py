from __future__ import annotations


PLUGIN_CATALOG = [
    {
        "key": "qinghu-ai",
        "name": "青虎AI",
        "category": "AI 内容",
        "description": "商品主图、详情图、商品视频与电商 AI 创作工具。",
        "url": "https://www.iqinghu.com/",
        "domain": "iqinghu.com",
        "badge": "AI",
    },
    {
        "key": "yimiaotong",
        "name": "译秒通",
        "category": "翻译",
        "description": "商品标题、详情、图片和跨境沟通场景的第三方翻译工具。",
        "url": "https://www.yytranslate.com/",
        "domain": "yytranslate.com",
        "badge": "译",
    },
    {
        "key": "feikua",
        "name": "飞跨浏览器",
        "category": "浏览器与 RPA",
        "description": "多店铺环境隔离、安全浏览器与自动化任务工具。",
        "url": "https://www.feikua.net/product/rpa.html",
        "domain": "feikua.net",
        "badge": "RPA",
    },
    {
        "key": "1688",
        "name": "1688招货源",
        "category": "货源",
        "description": "进入 1688 查找货源、供应商和采购价格。",
        "url": "https://www.1688.com/",
        "domain": "1688.com",
        "badge": "源",
    },
    {
        "key": "captanai",
        "name": "智能数据分析",
        "category": "数据分析",
        "description": "通过 CAPTAIN 智能分析工作台查看经营数据与分析结果。",
        "url": "https://captanai.com/workbench/",
        "domain": "captanai.com",
        "badge": "数",
    },
]


PLUGINS_BY_KEY = {item["key"]: item for item in PLUGIN_CATALOG}
