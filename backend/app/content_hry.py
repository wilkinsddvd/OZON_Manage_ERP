from __future__ import annotations

import re
from copy import deepcopy
from typing import Any


BASE_CONTENT: dict[str, Any] = {
    "brand": {
        "name": "Ozon管家",
        "english_name": "AI Agent",
        "product": "Ozon 自动化选品与运营桌面端",
        "tagline": "从 Ozon 选品到 1688 货源、上架、采购与利润管理",
    },
    "nav": [
        {"label": "真实工作台", "href": "#showcase"},
        {"label": "常见问题", "href": "#faq"},
    ],
    "hero": {
        "label": "Ozon 自动化选品与运营桌面端",
        "headline": "AI 自动化电商运营",
        "highlight": "把跨境电商变成无人化",
        "description": "Ozon管家把 Ozon 商品研究、1688 货源匹配、批量上架、多店商品、订单采购、促销库存和利润数据集中到一个 Windows 桌面工作台。",
        "primary_cta": "领取功能方案",
        "secondary_cta": "查看真实功能",
        "proof": [
            {"value": "选品 + 货源", "label": "Ozon 与 1688 串联"},
            {"value": "批量执行", "label": "上架、采购与库存"},
            {"value": "利润可见", "label": "成本与盈亏核算"},
        ],
    },
    "sections": {
        "stats": {
            "kicker": "LIGHTWEIGHT · RELIABLE",
            "title": "免费试用 15 天，轻松跑通 Ozon 运营",
            "description": "安装即用，一个工作台完成选品、上架、采购、库存和利润管理，好用再续费。",
        },
        "capabilities": {
            "kicker": "LIGHTWEIGHT OZON OPERATIONS",
            "title": "少操作，多出单，利润看得见",
            "description": "用更少的操作完成选品、上架、采购、库存和利润管理。",
        },
        "workflow": {
            "kicker": "START LIGHT · GROW STEADY",
            "title": "4 步开始，15 天试用看清价值",
            "description": "从免费开通到店铺接入，再到日常运营和利润复盘，路径简单清楚。",
        },
        "teams": {
            "kicker": "BUILT FOR OZON GROWTH",
            "title": "不论你现在在哪一步，都能简单开始",
            "description": "已经有店铺，或想通过电商赚钱，都能从免费试用开始。",
        },
        "story": {
            "kicker": "RELIABLE BY DESIGN",
            "title": "可靠，不只是一个口号",
            "description": "关键价格、库存、活动和采购动作保留处理路径，重要操作可以人工确认。",
        },
        "faq": {
            "kicker": "BEFORE YOUR FREE TRIAL",
            "title": "试用前，你最关心的 5 件事",
            "description": "软件轻量化、可靠性、接入和续费，直接说清楚。",
        },
        "contact": {
            "kicker": "START YOUR 15-DAY TRIAL",
            "title": "领取 15 天免费试用",
            "description": "留下店铺状态和经营需求，顾问帮你判断先从哪个环节开始。",
        },
    },
    "form_defaults": {
        "market": "俄罗斯",
        "team_type": "Ozon 一人店",
        "solution": "Ozon 选品与 1688 货源匹配",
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
        {"value": "8 类", "label": "桌面端核心工作区"},
        {"value": "选品", "label": "Ozon 商品与店铺扫描"},
        {"value": "1688", "label": "货源匹配与毛利核算"},
        {"value": "多店", "label": "商品、订单和库存统一"},
    ],
    "capabilities": [
        {
            "number": "01",
            "title": "Ozon 商品与店铺选品",
            "description": "按类目、月销量、价格、物流和商品数据筛选 Ozon 商品，支持商品链接、店铺 ID 和卖家店铺扫描。",
            "tag": "SELECTION",
        },
        {
            "number": "02",
            "title": "1688 货源与利润匹配",
            "description": "匹配 1688 同款货源，结合采购价、国内运费、rFBS 运费、佣金和贴单费核算目标毛利。",
            "tag": "SOURCING",
        },
        {
            "number": "03",
            "title": "批量上架与模板",
            "description": "按 SKU、售价、最低价、重量和长宽高批量提交 Ozon，支持上架模板、失败重上和图片处理。",
            "tag": "LISTING",
        },
        {
            "number": "04",
            "title": "Ozon 多店商品管理",
            "description": "集中查看多店商品价格、库存、状态、活动和成本，使用自然语言规则完成 AI 筛选。",
            "tag": "PRODUCTS",
        },
        {
            "number": "05",
            "title": "订单、采购与贴单",
            "description": "集中处理 Ozon 订单状态、货源信息、国内采购、贴单、rFBS 运单和 OGL 物流记录。",
            "tag": "FULFILLMENT",
        },
        {
            "number": "06",
            "title": "促销、库存与价格保护",
            "description": "管理平台和店铺自建活动，批量报名、退出、设置活动价与最低价保护，并批量修改仓库库存。",
            "tag": "PROMOTION",
        },
        {
            "number": "07",
            "title": "利润看板与经营复盘",
            "description": "汇总收入、成本、订单和店铺余额，按商品和店铺查看盈利表现及经营异常。",
            "tag": "PROFIT",
        },
        {
            "number": "08",
            "title": "AI 合规与通知辅助",
            "description": "按标题扫描疑似违禁品和危险品牌，筛选亏损商品，并使用已配置 AI 翻译 Ozon 官方通知。",
            "tag": "AI ASSIST",
        },
    ],
    "markets": [
        {
            "label": "Ozon 一人店",
            "code": "SOLO",
            "description": "一个人完成选品、货源、上架和订单采购",
        },
        {
            "label": "Ozon 多店团队",
            "code": "MULTI",
            "description": "统一管理多店商品、活动、库存和订单",
        },
        {
            "label": "工厂与 1688 供应链",
            "code": "SUPPLY",
            "description": "把货源与 Ozon 商品机会、成本和毛利进行匹配",
        },
        {
            "label": "跨境运营服务商",
            "code": "SERVICE",
            "description": "用标准工作台承接 Ozon 选品、上架和采购服务",
        },
    ],
}


LANDING_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ozon-erp": (
        "ozon erp",
        "ozon管家",
        "ozon运营",
        "ozon店铺",
        "ozon刊登",
        "ozon上架",
        "ozon电商",
        "ozon代运营",
        "俄罗斯电商",
        "俄罗斯 ozon",
        "wildberries",
        "wb店铺",
        "яндекс маркет",
    ),
    "ozon-selection": (
        "ozon选品",
        "ozon自动选品",
        "ozon选品软件",
        "ozon选品工具",
        "ozon店铺扫描",
        "ozon商品筛选",
        "俄罗斯选品",
        "ozon采集",
    ),
    "1688-sourcing": (
        "1688选品",
        "1688找货",
        "1688货源",
        "1688同款",
        "ozon1688",
        "ozon货源",
        "跨境货源匹配",
        "货源利润核算",
    ),
    "purchase-fulfillment": (
        "ozon采购",
        "ozon订单管理",
        "ozon贴单",
        "ozon rfbs",
        "rfbs运单",
        "ogl物流",
        "ozon履约",
        "ozon发货",
    ),
    "ai-erp": (
        "ai 电商 erp",
        "ai电商erp",
        "ai erp",
        "ai自动化运营",
        "ai自动运营",
        "ai电商",
        "智能电商erp",
        "电商ai",
        "电商自动化",
        "自动运营",
        "ai运营",
    ),
    "one-person-company": (
        "一人公司",
        "一个人公司",
        "单人公司",
        "一人电商",
        "一人跨境电商",
        "一个人做跨境电商",
        "个人跨境电商",
        "跨境电商创业",
        "单人运营",
        "一个人运营",
        "one person company",
        "opc",
    ),
    "multi-store": (
        "多店铺 erp",
        "多店铺erp",
        "多店铺管理",
        "多店运营",
        "多平台店铺",
        "多平台运营",
        "跨境多店铺",
        "跨境电商 erp",
        "跨境电商erp",
        "电商 erp",
        "电商erp",
        "店铺管理",
        "店群管理",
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
            "Ozon管家｜软件轻量化的 Ozon 运营工具，免费试用 15 天",
            "Ozon管家是软件轻量化、可靠的 Ozon 运营工具。免费试用 15 天，好用再续费，帮助店铺成长并提升经营利润。",
        )
    },
    "ozon-erp": {
        "content": _landing_content(
            "ozon-erp",
            "/lp/ozon-erp",
            "Ozon管家｜Ozon 选品与店群运营桌面端",
            "面向 Ozon 卖家的桌面运营工具，集中管理选品、1688 货源、批量上架、多店商品、订单采购、促销库存和利润数据。",
            hero={
                "label": "Ozon 选品与店群运营桌面端",
                "headline": "把 Ozon 多店运营",
                "highlight": "收进一个桌面工作台",
                "description": "从 Ozon 商品和卖家店铺选品，到 1688 货源核价、批量上架、订单采购、库存促销与利润复盘，用真实业务模块连接完整运营链路。",
                "primary_cta": "获取 Ozon 功能方案",
                "secondary_cta": "查看核心模块",
                "proof": [
                    {"value": "Ozon", "label": "选品与多店商品"},
                    {"value": "1688", "label": "货源匹配与毛利"},
                    {"value": "采购", "label": "订单、贴单与物流"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "OZON OPERATIONS WORKSPACE",
                    "title": "让 Ozon 商品、订单、采购和利润进入同一套流程",
                    "description": "多店商品、订单、采购、活动、库存和经营数据集中管理，减少跨后台复制和重复核对。",
                },
                "capabilities": {
                    "kicker": "BUILT FOR OZON SELLERS",
                    "title": "围绕 Ozon 日常运营，覆盖八个真实工作区",
                    "description": "选品、货源、上架、商品、订单、采购、促销库存和利润分析均有独立管理入口。",
                },
                "workflow": {
                    "kicker": "OZON OPERATING LOOP",
                    "title": "从 Ozon 商品机会到 1688 采购履约",
                    "description": "先完成商品筛选和成本核算，再执行上架、订单采购、贴单物流和利润复盘，形成可核对的运营链路。",
                },
                "teams": {
                    "kicker": "FOR OZON SELLERS",
                    "title": "适合不同阶段的 Ozon 卖家",
                    "description": "一人店、多店团队、1688 供应链和运营服务商都可以从最耗时环节开始接入。",
                },
                "contact": {
                    "kicker": "START OZON OPERATIONS",
                    "title": "领取 Ozon 店群运营功能方案",
                    "description": "告诉我们店铺数量、SKU、订单量、采购方式和当前瓶颈，我们会给出适合的模块组合。",
                },
            },
            stats=[
                {"value": "多店", "label": "Ozon 商品与订单统一"},
                {"value": "选品", "label": "商品与卖家店铺扫描"},
                {"value": "货源", "label": "1688 成本与毛利"},
                {"value": "履约", "label": "采购、贴单和物流"},
            ],
            form_defaults={
                "solution": "Ozon 店群运营",
            },
        )
    },
    "ai-erp": {
        "content": _landing_content(
            "ai-erp",
            "/lp/ai-erp",
            "Ozon管家｜AI 辅助 Ozon 选品与商品运营",
            "用 AI 辅助筛选 Ozon 店铺商品、扫描疑似违禁品、识别采购图片和翻译平台通知，并结合规则完成批量上架、库存和活动操作。",
            hero={
                "label": "AI 辅助 Ozon 选品与商品运营",
                "headline": "让 AI 辅助判断",
                "highlight": "让规则执行批量操作",
                "description": "Ozon管家把 AI 用于多店商品筛选、违禁品扫描、通知翻译和货源识别，再把价格、库存、上架和活动操作交给可核对的工作流程。",
                "primary_cta": "获取 AI 功能方案",
                "secondary_cta": "查看 AI 使用场景",
                "proof": [
                    {"value": "AI 筛选", "label": "多店商品规则查询"},
                    {"value": "AI 扫描", "label": "违禁品风险初筛"},
                    {"value": "人工确认", "label": "关键经营动作"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "AI-ASSISTED OZON OPERATIONS",
                    "title": "AI 负责辅助识别，批量任务负责执行",
                    "description": "先由 AI 和规则缩小商品范围、发现风险并整理信息，再由明确的批量操作完成价格、库存、活动和上架。",
                },
                "capabilities": {
                    "kicker": "PRACTICAL AI SCENARIOS",
                    "title": "AI 用在能够验证结果的 Ozon 运营场景",
                    "description": "商品筛选、违禁品扫描、Ozon 通知翻译、采购图片识别和选品数据补全均已对应到桌面端功能。",
                },
                "workflow": {
                    "kicker": "AI PLUS RULES",
                    "title": "AI 给出结果，规则和人工决定是否执行",
                    "description": "AI 输出筛选或识别结果，经营者再按利润、库存、价格和平台政策确认后续动作。",
                },
                "contact": {
                    "kicker": "DESIGN YOUR AI WORKFLOW",
                    "title": "获取 Ozon 运营 AI 功能诊断",
                    "description": "留下店铺、SKU、订单量和人工瓶颈，我们会说明适合使用 AI 筛选、合规扫描或批量规则的具体环节。",
                },
            },
            stats=[
                {"value": "AI", "label": "多店商品自然语言筛选"},
                {"value": "扫描", "label": "疑似违禁品与品牌"},
                {"value": "翻译", "label": "Ozon 官方通知"},
                {"value": "人工", "label": "关键操作确认"},
            ],
        )
    },
    "one-person-company": {
        "content": _landing_content(
            "one-person-company",
            "/lp/one-person-company",
            "Ozon管家｜一个人做 Ozon 店的选品采购工具",
            "面向 Ozon 一人卖家的桌面工作台，用选品、1688 货源、批量上架、订单采购和利润分析减少重复操作。",
            hero={
                "label": "Ozon 一人店 · 选品采购运营工具",
                "headline": "一个人",
                "highlight": "也能管理一条 Ozon 商品链路",
                "description": "从 Ozon 商品筛选、1688 货源和毛利核算，到批量上架、订单采购和利润复盘，把每天的重复操作集中到桌面端完成。",
                "primary_cta": "获取一人店方案",
                "secondary_cta": "查看一人店流程",
                "proof": [
                    {"value": "1 人", "label": "负责经营与决策"},
                    {"value": "桌面端", "label": "集中完成日常操作"},
                    {"value": "多店", "label": "逐步扩展经营范围"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "THE ONE-PERSON OZON SELLER",
                    "title": "把选品和采购的重复核对集中起来",
                    "description": "商品数据、货源成本、上架参数、订单采购和利润结果进入同一工作台，减少在多个网页和表格之间来回切换。",
                },
                "capabilities": {
                    "kicker": "BUILT FOR SOLO OZON SELLERS",
                    "title": "一套桌面端承担 Ozon 日常运营操作",
                    "description": "选品、1688 匹配、批量上架、订单采购、库存促销和利润数据都可以在一个软件中处理。",
                },
                "teams": {
                    "kicker": "START SMALL, RUN CONTROLLED",
                    "title": "从一家 Ozon 店铺开始建立可复用流程",
                    "description": "先把选品、上架和采购跑顺，再扩展到多店商品、库存活动和利润分析。",
                },
                "contact": {
                    "kicker": "BUILD YOUR OZON WORKFLOW",
                    "title": "领取 Ozon 一人店工具路线",
                    "description": "告诉我们每天最耗时的选品、上架、采购或库存环节，我们会给出适合的一人店功能路径。",
                },
            },
            stats=[
                {"value": "1 人", "label": "经营一家 Ozon 店"},
                {"value": "选品", "label": "商品与货源匹配"},
                {"value": "批量", "label": "上架和库存操作"},
                {"value": "可扩展", "label": "逐步增加店铺规模"},
            ],
            form_defaults={
                "team_type": "Ozon 一人店",
            },
        )
    },
    "multi-store": {
        "content": _landing_content(
            "multi-store",
            "/lp/multi-store",
            "Ozon管家｜Ozon 多店商品、订单与利润管理",
            "用一套 Windows 桌面工作台管理多家 Ozon 店铺的商品、订单、采购、促销、库存和利润数据。",
            hero={
                "label": "Ozon 多店运营 · 统一商品与订单",
                "headline": "多家 Ozon 店铺",
                "highlight": "用一套桌面工作台管理",
                "description": "集中查看多店商品、价格、库存、活动和订单，统一执行批量上架、库存、促销和采购操作。",
                "primary_cta": "获取 Ozon 多店方案",
                "secondary_cta": "查看多店协同流程",
                "proof": [
                    {"value": "统一", "label": "多店商品和订单"},
                    {"value": "批量", "label": "价格库存和活动"},
                    {"value": "可核对", "label": "采购与利润数据"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "ONE DESKTOP FOR EVERY OZON STORE",
                    "title": "Ozon 多店运营，不再依赖反复切换后台",
                    "description": "商品、订单、采购、活动、库存和利润数据集中到统一视图，便于团队发现异常并执行批量操作。",
                },
                "capabilities": {
                    "kicker": "OZON MULTI-STORE OPERATIONS",
                    "title": "统一商品、统一订单、统一采购与利润",
                    "description": "为不同 Ozon 店铺查看和操作商品、活动、库存、订单采购及经营数据。",
                },
                "workflow": {
                    "kicker": "OZON STORE GROUP LOOP",
                    "title": "从多店商品扫描，到订单采购和利润汇总",
                    "description": "选品后批量上架到不同店铺，订单进入采购和物流流程，最终回到利润看板复盘经营结果。",
                },
                "teams": {
                    "kicker": "FOR OZON STORE GROUPS",
                    "title": "适合 Ozon 店群团队与运营服务商",
                    "description": "用统一流程降低多店商品、活动、库存、订单采购和利润核对成本。",
                },
                "contact": {
                    "kicker": "SCALE OZON OPERATIONS",
                    "title": "领取 Ozon 多店管理诊断",
                    "description": "告诉我们 Ozon 店铺数量、SKU、订单规模和团队分工，我们会梳理最值得优先统一的运营流程。",
                },
            },
            stats=[
                {"value": "多店", "label": "Ozon 商品统一查看"},
                {"value": "跨店", "label": "价格、库存和活动"},
                {"value": "采购", "label": "订单与物流集中处理"},
                {"value": "利润", "label": "成本和盈亏复盘"},
            ],
            form_defaults={
                "team_type": "Ozon 多店团队",
                "solution": "Ozon 多店运营",
            },
        )
    },
    "ozon-selection": {
        "content": _landing_content(
            "ozon-selection",
            "/lp/ozon-selection",
            "Ozon 选品软件｜Ozon管家自动选品与店铺扫描",
            "Ozon管家支持 Ozon 商品链接、SKU、店铺 ID 和卖家店铺扫描，按类目、月销量、价格、重量、1688 销量与毛利筛选商品。",
            hero={
                "label": "Ozon 选品软件 · 商品与卖家店铺扫描",
                "headline": "批量扫描 Ozon 商品",
                "highlight": "先筛选机会，再核算货源和毛利",
                "description": "从 Ozon 商品和卖家店铺开始，按类目、销量、价格、物流和商品数据过滤，再连接 1688 货源、销量、相似度与利润阈值。",
                "primary_cta": "获取 Ozon 选品方案",
                "secondary_cta": "查看选品工作流",
                "proof": [
                    {"value": "多入口", "label": "SKU、链接与店铺扫描"},
                    {"value": "可配置", "label": "类目与销量阈值"},
                    {"value": "可追踪", "label": "排除与跳过原因"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "OZON PRODUCT RESEARCH",
                    "title": "把 Ozon 选品拆成可重复执行的筛选流程",
                    "description": "从商品来源到基础数据、1688 货源、图片相似度和毛利阈值，逐步筛选并保留通过或排除原因。",
                },
                "capabilities": {
                    "kicker": "SELECTION RULES",
                    "title": "按真实商品和供应链条件筛选",
                    "description": "支持商品链接、SKU、卖家店铺、类目、销量、价格、物流、1688 年销量、相似度和最低毛利率。",
                },
                "workflow": {
                    "kicker": "SELECTION WORKFLOW",
                    "title": "商品进入任务后，按阶段过滤并记录结果",
                    "description": "同一商品可自动补充规格，通过后继续扫描卖家店铺；不符合条件的商品可查看跳过或排除原因。",
                },
                "contact": {
                    "kicker": "START OZON SELECTION",
                    "title": "领取 Ozon 选品规则诊断",
                    "description": "告诉我们类目、目标售价、重量、月销量和供应商条件，我们会整理适合的筛选规则。",
                },
            },
            stats=[
                {"value": "SKU/链接", "label": "单个商品输入"},
                {"value": "店铺 ID", "label": "卖家店铺批量扫描"},
                {"value": "1688", "label": "货源与销量匹配"},
                {"value": "毛利", "label": "目标利润筛选"},
            ],
            form_defaults={"solution": "Ozon 自动选品"},
        )
    },
    "1688-sourcing": {
        "content": _landing_content(
            "1688-sourcing",
            "/lp/1688-sourcing",
            "Ozon 1688 货源匹配｜Ozon管家找货与利润核算",
            "Ozon管家将 Ozon 商品与 1688 货源匹配，综合采购价、国内运费、rFBS 运费、Ozon 佣金和贴单费核算目标毛利。",
            hero={
                "label": "Ozon × 1688 · 货源匹配与利润核算",
                "headline": "找到 Ozon 商品货源",
                "highlight": "先算清成本，再决定是否上架",
                "description": "用图片和商品信息匹配 1688 货源，读取采购价格、国内运费和销售数据，再结合 rFBS 运费、佣金和贴单费计算毛利。",
                "primary_cta": "获取货源匹配方案",
                "secondary_cta": "查看利润核算方式",
                "proof": [
                    {"value": "1688", "label": "同款货源匹配"},
                    {"value": "成本", "label": "采购与运费拆分"},
                    {"value": "毛利", "label": "按目标利润筛选"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "SOURCE WITH MARGIN IN MIND",
                    "title": "不要把找到货源当成选品完成",
                    "description": "采购价只是成本的一部分，还需要把国内运费、rFBS 运费、Ozon 佣金和贴单费一并放入毛利计算。",
                },
                "capabilities": {
                    "kicker": "SOURCING COST MODEL",
                    "title": "货源、采购、运费和平台费用一起核算",
                    "description": "桌面端展示商品成本、1688 国内运费、rFBS 运费、Ozon 佣金、贴单费和目标售价对应的毛利结果。",
                },
                "workflow": {
                    "kicker": "FROM PRODUCT TO SOURCE",
                    "title": "从 Ozon 商品信息找到可执行的采购参数",
                    "description": "完成货源匹配后，可记录固定采购成本、国内运费、供应商链接和商品备注，供后续上架与采购使用。",
                },
                "contact": {
                    "kicker": "CHECK YOUR SOURCING RULES",
                    "title": "领取 Ozon 货源与毛利诊断",
                    "description": "告诉我们类目、采购价区间、重量、目标售价和物流渠道，我们会梳理适合的货源与利润阈值。",
                },
            },
            stats=[
                {"value": "同款", "label": "1688 商品匹配"},
                {"value": "采购价", "label": "商品成本和运费"},
                {"value": "平台费", "label": "佣金与贴单费"},
                {"value": "毛利", "label": "目标售价利润"},
            ],
            form_defaults={"solution": "1688 货源与毛利核算"},
        )
    },
    "purchase-fulfillment": {
        "content": _landing_content(
            "purchase-fulfillment",
            "/lp/purchase-fulfillment",
            "Ozon 订单采购与履约｜贴单、rFBS 和 OGL 管理",
            "Ozon管家把订单、1688 采购、货源信息、贴单、rFBS 运单和 OGL 物流数据放到同一工作流中管理。",
            hero={
                "label": "Ozon 订单采购与履约工作台",
                "headline": "订单进入后",
                "highlight": "采购、贴单、运单和物流一起推进",
                "description": "集中查看 Ozon 订单状态，登记货源和国内采购，分配贴单与运单，并管理 rFBS、CEL、跨境巴士和 OGL 物流信息。",
                "primary_cta": "获取采购履约方案",
                "secondary_cta": "查看订单工作流",
                "proof": [
                    {"value": "订单", "label": "多店状态集中查看"},
                    {"value": "采购", "label": "货源与国内单管理"},
                    {"value": "物流", "label": "rFBS、CEL 与 OGL"},
                ],
            },
            sections={
                "stats": {
                    "kicker": "ORDER TO PURCHASE",
                    "title": "把 Ozon 订单转化为可执行的采购与物流记录",
                    "description": "订单商品、货源链接、采购金额、贴单、国内运单和物流状态相互关联，减少人工跨表核对。",
                },
                "capabilities": {
                    "kicker": "FULFILLMENT WORKSPACE",
                    "title": "订单、采购、贴单和物流数据保持关联",
                    "description": "支持订单筛选、状态操作、货源信息、采购单、贴单分配、rFBS 运单、CEL 查询和 OGL 采购记录。",
                },
                "workflow": {
                    "kicker": "FULFILLMENT FLOW",
                    "title": "从订单读取到采购完成和物流回传",
                    "description": "先确认订单和商品，再登记国内采购与贴单，完成运单和物流操作，并将采购记录关联回 Ozon 订单。",
                },
                "contact": {
                    "kicker": "REVIEW YOUR FULFILLMENT",
                    "title": "领取 Ozon 采购履约诊断",
                    "description": "告诉我们日均订单、采购平台、物流渠道、贴单方式和异常环节，我们会给出对应的工作流配置建议。",
                },
            },
            stats=[
                {"value": "多店", "label": "Ozon 订单状态"},
                {"value": "1688", "label": "国内货源与采购"},
                {"value": "贴单", "label": "包裹和取件信息"},
                {"value": "OGL", "label": "物流采购与预报"},
            ],
            form_defaults={"solution": "Ozon 订单采购与履约"},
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
