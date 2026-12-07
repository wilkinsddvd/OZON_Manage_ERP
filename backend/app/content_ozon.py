from __future__ import annotations

import re
from copy import deepcopy
from typing import Any


BASE_CONTENT: dict[str, Any] = {
    "brand": {
        "name": "Ozon管家",
        "english_name": "AI Agent",
        "product": "Ozon 自动化运营系统与全程合作",
        "tagline": "把真实 Ozon 运营工具与全程服务开放给合作伙伴",
    },
    "nav": [
        {"label": "合作流程", "href": "#process"},
        {"label": "合作问答", "href": "#faq"},
        {"label": "申请试用", "href": "#contact"},
    ],
    "hero": {
        "label": "Ozon管家招商 · 共享真实自动化运营能力",
        "headline": "AI 自动化电商运营",
        "highlight": "把跨境电商变成无人化",
        "description": "Ozon管家基于真实 Ozon 桌面系统，把选品、1688 货源、批量上架、多店商品、订单采购、促销库存和利润管理能力开放给合作伙伴，并提供系统接入、运营方法与全程陪跑。",
        "primary_cta": "申请招商合作",
        "secondary_cta": "查看合作流程",
        "proof": [
            {"value": "真实系统", "label": "八大桌面工作区"},
            {"value": "可复制", "label": "标准运营流程"},
            {"value": "全程服务", "label": "接入到持续陪跑"},
        ],
    },
    "sections": {
        "stats": {
            "kicker": "LIGHTWEIGHT PARTNERSHIP",
            "title": "软件轻量化，合作更可靠",
            "description": "免费试用 15 天，好用再续费。把 Ozon 产品能力变成你的长期业务。",
        },
        "capabilities": {
            "kicker": "ONE LIGHT TOOL · MORE WAYS TO EARN",
            "title": "一套轻量化软件，帮你和客户多赚钱",
            "description": "已有店铺、准备入局、工厂供应链或渠道服务，都能找到适合的合作方式。",
        },
        "workflow": {
            "kicker": "PARTNER IN 4 SIMPLE STEPS",
            "title": "合作不复杂，4 步开始",
            "description": "免费试用、选择合作、接入培训、持续复盘。",
        },
        "teams": {
            "kicker": "BUILT FOR PARTNERS",
            "title": "软件轻量，合作更可靠",
            "description": "软件安装即用，不用从零搭系统。先试用，再一起把业务跑起来。",
        },
        "story": {
            "kicker": "RELIABLE PARTNERSHIP",
            "title": "产品可靠，合作才能长久",
            "description": "关键商品、价格、库存、采购和履约动作有清晰处理路径。",
        },
        "faq": {
            "kicker": "PARTNER FREE TRIAL",
            "title": "合作试用前，先了解这几件事",
            "description": "先试用真实软件，再决定合作方式。",
        },
        "contact": {
            "kicker": "START YOUR PARTNER TRIAL",
            "title": "申请 15 天免费试用",
            "description": "留下店铺、供应链或渠道资源，顾问帮你匹配适合的合作方式。",
        },
    },
    "form_defaults": {
        "market": "俄罗斯",
        "team_type": "Ozon 卖家合作",
        "solution": "Ozon 选品与店群运营合作",
    },
    "platforms": [
        "Ozon Seller",
        "1688",
        "CEL",
        "OGL",
        "跨境巴士",
        "rFBS",
    ],
    "stats": [
        {"value": "8 类", "label": "可交付产品工作区"},
        {"value": "多店", "label": "Ozon 商品与订单"},
        {"value": "1688", "label": "货源与利润能力"},
        {"value": "全程", "label": "接入、培训与陪跑"},
    ],
    "capabilities": [
        {
            "number": "01",
            "title": "Ozon 商品与店铺选品",
            "description": "产品支持商品链接、SKU、店铺 ID 和卖家店铺扫描，并按类目、销量、价格与物流规则筛选。",
            "tag": "SELECTION",
        },
        {
            "number": "02",
            "title": "1688 货源与毛利匹配",
            "description": "匹配 1688 同款货源，结合采购、运费、Ozon 佣金和贴单费核算商品毛利。",
            "tag": "SOURCING",
        },
        {
            "number": "03",
            "title": "Ozon 批量上架与模板",
            "description": "按 SKU、售价、最低价、重量和尺寸批量上架，支持模板、失败重上和商品图片处理。",
            "tag": "LISTING",
        },
        {
            "number": "04",
            "title": "Ozon 多店商品与利润",
            "description": "集中查看商品价格、库存、活动、成本和状态，并以统一视图管理多店经营数据。",
            "tag": "PRODUCTS",
        },
        {
            "number": "05",
            "title": "订单、采购与贴单履约",
            "description": "连接 Ozon 订单、1688 采购、货源信息、贴单、rFBS 运单以及 OGL 物流记录。",
            "tag": "FULFILLMENT",
        },
        {
            "number": "06",
            "title": "促销、库存与价格保护",
            "description": "管理活动和促销价格范围，批量执行报名、退出、最低价保护和仓库库存修改。",
            "tag": "PROMOTION",
        },
        {
            "number": "07",
            "title": "利润看板与经营复盘",
            "description": "集中查看收入、成本、订单和店铺余额，帮助合作伙伴建立可复盘的经营分析能力。",
            "tag": "PROFIT",
        },
        {
            "number": "08",
            "title": "AI 筛选与合规辅助",
            "description": "使用 AI 做商品自然语言筛选、疑似违禁品扫描、采购识别和 Ozon 通知翻译。",
            "tag": "AI ASSIST",
        },
    ],
    "markets": [
        {
            "label": "Ozon 卖家合作",
            "code": "SELLER",
            "description": "用成熟工具和服务提升现有 Ozon 店铺运营能力",
        },
        {
            "label": "城市与区域伙伴",
            "code": "CITY",
            "description": "连接本地商家、产业带和 Ozon 运营服务需求",
        },
        {
            "label": "工厂与 1688 供应链",
            "code": "SUPPLY",
            "description": "把产品、货源和成本能力接入 Ozon 选品与采购流程",
        },
        {
            "label": "跨境运营服务商",
            "code": "SERVICE",
            "description": "用标准工作台承接客户选品、上架、采购和利润服务",
        },
    ],
}


LANDING_KEYWORDS: dict[str, tuple[str, ...]] = {
    "partner": (
        "ozon招商",
        "ozon合作",
        "ozon代理",
        "跨境招商",
        "招商合作",
        "区域代理",
        "城市合伙人",
        "跨境合伙人",
        "招商加盟",
        "项目招商",
        "合作伙伴招募",
    ),
    "agent-team": (
        "一个人顶20个人",
        "一个人顶20人",
        "一个人管理20人",
        "20人团队",
        "agent团队",
        "ai团队",
        "agent管理",
        "一个人团队",
        "智能运营团队",
    ),
    "order-growth": (
        "跨境爆单",
        "ozon爆单",
        "订单增长",
        "跨境订单",
        "ozon订单",
        "订单管理",
        "稳定出单",
        "快速出单",
        "爆单系统",
    ),
    "win-online": (
        "赢在互联",
        "稳赢",
        "全程服务",
        "全托管",
        "携手共赢",
        "互联增长",
        "跨境增长合作",
    ),
}


def _landing_content(
    slug: str,
    path: str,
    title: str,
    description: str,
    *,
    hero: dict[str, Any] | None = None,
    sections: dict[str, dict[str, str]] | None = None,
    stats: list[dict[str, str]] | None = None,
    form_defaults: dict[str, str] | None = None,
) -> dict[str, Any]:
    content = deepcopy(BASE_CONTENT)
    normalized_path = "/" if path == "/" else f"{path.rstrip('/')}/"
    content["landing"] = {
        "slug": slug,
        "path": normalized_path,
        "title": title,
        "description": description,
    }
    if hero:
        content["hero"].update(hero)
    if sections:
        for section_name, section_content in sections.items():
            content["sections"][section_name].update(section_content)
    if stats:
        content["stats"] = stats
    if form_defaults:
        content["form_defaults"].update(form_defaults)
    return content


LANDING_PAGES: dict[str, dict[str, Any]] = {
    "home": {
        "content": _landing_content(
            "home",
            "/",
            "Ozon管家｜软件轻量化的 Ozon 合作产品，免费试用 15 天",
            "Ozon管家以轻量化、可靠的 Ozon 运营软件支撑合作伙伴。免费试用 15 天，好用再续费，帮助店铺成长并赚取更多利润。",
            hero={
                "label": "Ozon管家招商 · 共享真实自动化运营能力",
                "headline": "AI 自动化电商运营",
                "highlight": "把跨境电商变成无人化",
                "description": "面向 Ozon 卖家、城市伙伴、工厂供应链和跨境服务商，开放真实运营系统、标准工作流程和从接入到增长的全程服务。",
                "primary_cta": "申请招商合作",
                "secondary_cta": "查看合作能力",
                "proof": [
                    {"value": "8 大模块", "label": "真实 Ozon 运营能力"},
                    {"value": "1 套系统", "label": "商品采购利润协同"},
                    {"value": "全程服务", "label": "接入到运营陪跑"},
                ],
            },
        )
    },
    "partner": {
        "content": _landing_content(
            "partner",
            "/lp/partner",
            "Ozon管家招商合作｜共享 Ozon 自动化运营能力",
            "招募 Ozon 卖家、城市伙伴、工厂供应链与跨境服务商，共享真实 Ozon 选品、上架、采购、库存和利润工具，获得从接入到运营陪跑的全流程支持。",
            hero={
                "label": "OZON 跨境招商 · 携手长期增长",
                "headline": "携手 Ozon管家",
                "highlight": "共享 Ozon 自动化运营能力",
                "description": "把你的区域、产品和客户资源，与真实运行的 Ozon 桌面端、标准操作流程和全程服务连接起来。",
                "primary_cta": "申请招商合作",
                "secondary_cta": "查看伙伴支持",
                "proof": [
                    {"value": "真实产品", "label": "八类运营模块"},
                    {"value": "标准化", "label": "可复制交付流程"},
                    {"value": "全程服务", "label": "从启动到陪跑"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "PARTNER GROWTH MODEL",
                    "title": "把本地资源，接入一套可复制的 Ozon 运营系统",
                    "description": "你负责连接市场、客户和供应链，Ozon管家提供桌面系统、运营方法、项目交付和持续服务。",
                },
                "capabilities": {
                    "kicker": "PARTNER PRODUCT STACK",
                    "title": "招商合作，共享八类真实产品能力",
                    "description": "用同一套系统承接 Ozon 选品、1688 货源、批量上架、多店商品、订单采购、促销库存、利润和 AI 辅助。",
                },
                "workflow": {
                    "kicker": "PARTNER LAUNCH LOOP",
                    "title": "从合作评估到订单增长，一条路径携手推进",
                    "description": "明确区域、资源、目标与服务边界后，按阶段完成接入、配置、试运营和增长复盘。",
                },
                "teams": {
                    "kicker": "WHO WE PARTNER WITH",
                    "title": "寻找认同长期价值的合作伙伴",
                    "description": "适合拥有本地产业带、商家资源、供应链能力或跨境服务经验的伙伴。",
                },
                "contact": {
                    "kicker": "BECOME A PARTNER",
                    "title": "申请成为 Ozon管家合作伙伴",
                    "description": "留下区域、客户资源、供应链或运营服务基础，我们会评估适合你的产品组合和合作路径。",
                },
            },
            stats=[
                {"value": "Ozon", "label": "核心运营场景"},
                {"value": "1688", "label": "货源与毛利能力"},
                {"value": "多店", "label": "商品采购库存协同"},
                {"value": "全程", "label": "接入培训与陪跑"},
            ],
            form_defaults={
                "team_type": "城市合作伙伴",
                "solution": "城市与区域代理合作",
            },
        )
    },
    "agent-team": {
        "content": _landing_content(
            "agent-team",
            "/lp/agent-team",
            "一个人建立 Ozon 运营能力｜Ozon管家招商合作",
            "用 Ozon 桌面系统把选品、1688 货源、批量上架、多店商品、订单采购、促销库存和利润管理组织成一套可执行流程。",
            hero={
                "label": "Ozon 自动化运营 · 一个人建立完整业务能力",
                "headline": "1 个人",
                "highlight": "也能组织一套 Ozon 运营系统",
                "description": "选品、货源、上架、订单采购、活动和利润管理进入统一桌面工作台，经营决策仍由负责人掌握。",
                "primary_cta": "配置我的运营系统",
                "secondary_cta": "查看 Ozon 运营模块",
                "proof": [
                    {"value": "1 人", "label": "经营决策"},
                    {"value": "8 类", "label": "运营模块"},
                    {"value": "全链路", "label": "选品到利润"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "ONE-PERSON OZON OPERATIONS",
                    "title": "把一个人的时间集中在经营判断上",
                    "description": "商品筛选、货源匹配、批量上架、订单采购、库存活动和利润数据由桌面系统集中处理。",
                },
                "capabilities": {
                    "kicker": "ONE PERSON, A COMPLETE TOOLCHAIN",
                    "title": "一个人拥有完整的 Ozon 工具链",
                    "description": "从 Ozon 选品和 1688 货源，到批量上架、订单采购、促销库存与利润复盘均有对应工作区。",
                },
                "workflow": {
                    "kicker": "OPERATING WORKFLOW",
                    "title": "从商品发现，到采购、上架和利润复盘",
                    "description": "把关键运营动作组织成一条清晰链路，让一个人也能稳定推进多家店铺的日常业务。",
                },
                "teams": {
                    "kicker": "BUILD YOUR OPERATIONS",
                    "title": "从一家 Ozon 店开始，再扩展到多店和合作客户",
                    "description": "先跑通选品、上架和采购，再增加活动、库存、多店管理与利润分析能力。",
                },
                "contact": {
                    "kicker": "DESIGN YOUR OPERATIONS",
                    "title": "领取一个人 Ozon 运营系统方案",
                    "description": "告诉我们店铺规模、商品来源和每日最耗时工作，我们会规划适合的产品模块。",
                },
            },
            stats=[
                {"value": "1 人", "label": "掌握经营与决策"},
                {"value": "8 类", "label": "Ozon 运营模块"},
                {"value": "多店", "label": "商品订单统一"},
                {"value": "可扩展", "label": "从单店到合作客户"},
            ],
            form_defaults={
                "team_type": "Ozon 卖家合作",
                "solution": "Ozon 选品与店群运营合作",
            },
        )
    },
    "order-growth": {
        "content": _landing_content(
            "order-growth",
            "/lp/order-growth",
            "Ozon 选品、采购与订单增长｜Ozon管家招商合作",
            "围绕 Ozon 商品机会、1688 货源、批量上架、订单采购、贴单物流和利润复盘，建立可持续优化的运营闭环。",
            hero={
                "label": "订单增长链路 · 从选品到利润",
                "headline": "从商品机会",
                "highlight": "走向订单、采购与利润闭环",
                "description": "先把选品、货源、成本和上架参数做稳，再通过订单采购、促销库存和利润复盘持续优化经营效率。",
                "primary_cta": "诊断我的订单链路",
                "secondary_cta": "查看运营执行流程",
                "proof": [
                    {"value": "选品", "label": "寻找增长机会"},
                    {"value": "货源", "label": "1688成本与毛利"},
                    {"value": "复盘", "label": "利润数据沉淀"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "FROM ORDER TO GROWTH",
                    "title": "订单增长需要商品、货源、上架和履约共同支撑",
                    "description": "商品机会、采购成本、上架参数、订单库存和物流状态进入同一套工作流，便于持续发现问题。",
                },
                "capabilities": {
                    "kicker": "ORDER GROWTH WORKFLOW",
                    "title": "用真实桌面工具管理订单增长的关键环节",
                    "description": "从 Ozon 商品扫描到 1688 货源、批量上架、订单采购和利润复盘，每一步都有对应数据和操作入口。",
                },
                "workflow": {
                    "kicker": "ORDER GROWTH LOOP",
                    "title": "选品、上架、成交、履约、复盘，一条链路跑通",
                    "description": "订单、采购、活动和库存变化沉淀为经营数据，推动下一轮商品与运营优化。",
                },
                "contact": {
                    "kicker": "BUILD YOUR ORDER ENGINE",
                    "title": "领取 Ozon 订单增长与利润链路诊断",
                    "description": "告诉我们店铺、SKU、货源、日均订单和采购方式，我们会定位最值得优先优化的运营环节。",
                },
            },
            stats=[
                {"value": "选品", "label": "寻找需求机会"},
                {"value": "上架", "label": "提升商品转化"},
                {"value": "采购", "label": "订单与货源串联"},
                {"value": "复盘", "label": "持续优化增长"},
            ],
            form_defaults={
                "solution": "订单增长链路合作",
            },
        )
    },
    "win-online": {
        "content": _landing_content(
            "win-online",
            "/lp/win-online",
            "稳赢赢在互联｜Ozon管家全程服务招商",
            "Ozon管家提供从功能展示、业务诊断、系统接入到运营陪跑的全程合作，把真实 Ozon 工具和可执行方法带到合作项目中。",
            hero={
                "label": "全程服务 · 稳赢，赢在互联",
                "headline": "携手同行",
                "highlight": "稳赢，赢在互联",
                "description": "从功能展示到店铺接入，从选品上架到订单采购和利润复盘，Ozon管家与合作伙伴共同建立可持续的运营能力。",
                "primary_cta": "携手 Ozon管家",
                "secondary_cta": "查看全程服务",
                "proof": [
                    {"value": "诊断", "label": "明确增长路径"},
                    {"value": "陪跑", "label": "全程服务落地"},
                    {"value": "互联", "label": "系统协同增长"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "FULL-CYCLE PARTNERSHIP",
                    "title": "把服务贯穿项目全周期，让系统能力真正落地",
                    "description": "不只看软件是否启用，更关注店铺、团队、商品、采购和利润流程是否形成稳定运行。",
                },
                "capabilities": {
                    "kicker": "SYSTEM + SERVICE",
                    "title": "桌面系统承载业务，服务团队携手推进",
                    "description": "产品模块、运营方法、团队培训和阶段复盘共同组成全程合作。",
                },
                "workflow": {
                    "kicker": "TOGETHER ONLINE",
                    "title": "从携手启动，到 Ozon 运营流程稳定运行",
                    "description": "业务诊断、方案设计、系统接入、试运营、运营陪跑和阶段复盘逐层推进。",
                },
                "teams": {
                    "kicker": "LONG-TERM PARTNERSHIP",
                    "title": "选择长期主义，而不是一次性交付",
                    "description": "适合希望建立持续跨境经营能力、重视服务质量与长期合作的伙伴。",
                },
                "contact": {
                    "kicker": "WIN TOGETHER",
                    "title": "携手 Ozon管家，赢在互联",
                    "description": "提交当前业务与目标，我们会梳理全程服务内容、项目阶段和合作方式。",
                },
            },
            stats=[
                {"value": "诊断", "label": "项目起步"},
                {"value": "接入", "label": "系统落地"},
                {"value": "陪跑", "label": "运营支持"},
                {"value": "互联", "label": "长期协同"},
            ],
            form_defaults={
                "team_type": "渠道与服务商",
                "solution": "全程托管服务合作",
            },
        )
    },
}


def normalize_keyword(value: str) -> str:
    return re.sub(r"[\s·•,，。!?！？:：/\\|()（）_\-]+", "", value.casefold())


def resolve_landing_slug(
    landing: str | None = None,
    keyword: str | None = None,
) -> str:
    requested_slug = (landing or "").strip().casefold()
    if requested_slug in LANDING_PAGES:
        return requested_slug

    normalized_query = normalize_keyword(keyword or "")
    if not normalized_query:
        return "home"

    matches: list[tuple[int, str]] = []
    for slug, aliases in LANDING_KEYWORDS.items():
        for alias in aliases:
            normalized_alias = normalize_keyword(alias)
            if normalized_alias and normalized_alias in normalized_query:
                matches.append((len(normalized_alias), slug))
    if not matches:
        return "home"

    matches.sort(reverse=True)
    return matches[0][1]


def get_site_content(
    landing: str | None = None,
    keyword: str | None = None,
) -> dict[str, Any]:
    slug = resolve_landing_slug(landing=landing, keyword=keyword)
    content = deepcopy(LANDING_PAGES[slug]["content"])
    content["matched_keyword"] = keyword or None
    return content


SITE_CONTENT = get_site_content()
