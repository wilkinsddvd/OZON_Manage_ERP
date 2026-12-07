from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import WorkbenchFeedbackItem, WorkbenchFeedbackSetting
from .schemas import FeedbackPayload


DEFAULT_FEEDBACK_ITEMS = [
    "我最常用的是类目佣金查询，按售价档位自动匹配，找费率比翻表快很多。",
    "佣金表覆盖得很全，我查一级、二级类目和三档 RFBS 费率基本一屏就能确认。",
    "邮箱验证码登录很省事，不用额外记密码，我进工作台比较快。",
    "工具中心把常用的 AI、翻译、浏览器、商品和货源入口放在一起，我切换起来方便不少。",
    "报错时会给出错误码和请求编号，我反馈问题时能更快说清楚具体位置。",
    "表单提交前会检查手机号、微信号和邮箱，减少我填错后反复修改。",
    "昵称在左侧就能修改，我后续想调整称呼也很方便。",
    "我比较喜欢现在的亮色界面，模块切换和加载状态都很清楚。",
    "工作台名称和操作路径一致，我用起来不需要反复猜入口。",
    "外部工具会在新标签页打开，不影响我当前正在进行的操作。",
]

LEGACY_FEEDBACK_TEXTS = [
    "类目佣金按售价档位自动匹配，查询路径更直接。",
    "佣金数据覆盖 25 个一级类目、542 个二级类目和三档 RFBS 费率。",
    "邮箱验证码登录省去密码记忆，进入工作台更快。",
    "工具中心把 AI、翻译、浏览器、商品和货源入口集中在一处。",
    "错误提示包含错误码和请求编号，反馈问题更容易定位。",
    "公开表单会在提交前校验手机号、微信号和邮箱格式。",
    "账户昵称可以在工作台左侧随时点击修改。",
    "页面支持明亮主题和切换过场，功能入口更清楚。",
    "工作台模块名称和操作路径保持一致，减少理解成本。",
    "外部工具统一在新标签页打开，不影响当前工作台操作。",
]


async def ensure_feedback_seeded(db: AsyncSession) -> None:
    item_count = await db.scalar(
        select(func.count()).select_from(WorkbenchFeedbackItem)
    )
    changed = False
    if not item_count:
        for index, text in enumerate(DEFAULT_FEEDBACK_ITEMS):
            db.add(
                WorkbenchFeedbackItem(
                    text=text,
                    category="客户反馈",
                    enabled=True,
                    sort_order=index * 10,
                )
            )
        changed = True
    else:
        existing_items = list(
            (await db.execute(select(WorkbenchFeedbackItem))).scalars().all()
        )
        for item in existing_items:
            if item.text in LEGACY_FEEDBACK_TEXTS:
                item.text = DEFAULT_FEEDBACK_ITEMS[
                    LEGACY_FEEDBACK_TEXTS.index(item.text)
                ]
                item.category = "客户反馈"
                changed = True

    settings = await db.get(WorkbenchFeedbackSetting, 1)
    if not settings:
        db.add(WorkbenchFeedbackSetting(id=1))
        changed = True

    if changed:
        await db.commit()


async def get_feedback_payload(
    db: AsyncSession,
    *,
    enabled_only: bool,
) -> FeedbackPayload:
    await ensure_feedback_seeded(db)
    settings = await db.get(WorkbenchFeedbackSetting, 1)
    if not settings:
        settings = WorkbenchFeedbackSetting(id=1)
        db.add(settings)
        await db.commit()

    statement = select(WorkbenchFeedbackItem).order_by(
        WorkbenchFeedbackItem.sort_order,
        WorkbenchFeedbackItem.id,
    )
    if enabled_only:
        statement = statement.where(WorkbenchFeedbackItem.enabled.is_(True))
        statement = statement.limit(settings.display_count)
    items = list((await db.execute(statement)).scalars().all())
    return FeedbackPayload(
        items=items,
        display_count=settings.display_count,
        playback_seconds=settings.playback_seconds,
    )
