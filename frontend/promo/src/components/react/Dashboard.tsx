type MetricKey = "orders" | "gmv" | "conversion";

interface DashboardMetric {
  label: string;
  value: number;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  change: string;
  points: string;
}

const dashboardSeries: Record<
  MetricKey,
  DashboardMetric
> = {
  orders: {
    label: "多店商品",
    value: 7210,
    change: "+23.8%",
    points: "0,132 48,117 96,124 144,88 192,96 240,58 288,72 336,38 384,48 432,20",
  },
  gmv: {
    label: "今日订单",
    value: 1284,
    change: "+12.4%",
    points: "0,128 48,132 96,102 144,112 192,79 240,91 288,53 336,66 384,31 432,44",
  },
  conversion: {
    label: "待采购订单",
    value: 42,
    suffix: " 单",
    change: "需处理",
    points: "0,138 48,118 96,126 144,101 192,108 240,82 288,91 336,64 384,72 432,38",
  },
};

const orderRows = [
  { id: "OZ-20481", market: "订单采购 · 2 家店铺", amount: "18 SKU", status: "待采购" },
  { id: "OZ-92017", market: "店铺商品 · Ozon", amount: "143 商品", status: "参加活动" },
  { id: "OZ-53108", market: "违禁品扫描 · AI", amount: "3 商品", status: "待人工复核" },
];

const metricOrder: MetricKey[] = ["orders", "gmv", "conversion"];

function formatMetricValue(value: number, metric: DashboardMetric): string {
  const formatted =
    metric.decimals === undefined
      ? Math.round(value).toLocaleString("zh-CN")
      : value.toFixed(metric.decimals);
  return `${metric.prefix ?? ""}${formatted}${metric.suffix ?? ""}`;
}

export function HeroDashboard() {
  const metric = "orders" as MetricKey;
  const current = dashboardSeries[metric];
  const lastPoint = current.points.split(" ").at(-1)?.split(",") ?? ["432", "20"];

  return (
    <div className="dash-shell" aria-label="Ozon管家桌面端多店运营工作台">
      <div className="dash-glow" />
      <div className="dash-topbar">
        <div>
          <span className="eyebrow">OZON KEEPER DESKTOP</span>
          <h3>Ozon 多店运营工作台</h3>
        </div>
        <span className="live-badge">
          <i />
          LIVE
        </span>
      </div>

      <div className="metric-overview" aria-label="Ozon 运营核心指标">
        {metricOrder.map((key) => {
          const item = dashboardSeries[key];
          return (
            <article className="metric-overview-card" key={key}>
              <span>{item.label}</span>
              <strong>{formatMetricValue(item.value, item)}</strong>
              <small>{item.change}</small>
            </article>
          );
        })}
      </div>

      <div className="chart-panel">
        <div className="chart-labels">
          <span>00:00</span>
          <span>06:00</span>
          <span>12:00</span>
          <span>18:00</span>
          <span>24:00</span>
        </div>
        <svg key={metric} className="live-chart" viewBox="0 0 432 160" role="img" aria-label="Ozon 运营数据趋势图">
          <defs>
            <linearGradient id="chartFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#63d7ff" stopOpacity=".34" />
              <stop offset="100%" stopColor="#63d7ff" stopOpacity="0" />
            </linearGradient>
          </defs>
          {[30, 70, 110, 150].map((y) => (
            <line
              key={y}
              x1="0"
              x2="432"
              y1={y}
              y2={y}
              stroke="rgba(255,255,255,.08)"
            />
          ))}
          <polygon
            className="chart-area"
            points={`${current.points} 432,160 0,160`}
            fill="url(#chartFill)"
          />
          <polyline
            className="chart-line-draw"
            points={current.points}
            fill="none"
            stroke="#63d7ff"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
            pathLength={1}
          />
          <circle className="chart-live-halo" cx={lastPoint[0]} cy={lastPoint[1]} r="12" />
          <circle className="chart-live-point" cx={lastPoint[0]} cy={lastPoint[1]} r="5" />
        </svg>
      </div>

      <div className="order-list">
        <div className="order-list-head">
          <span className="order-live-title"><i /> 工作台动态</span>
          <button type="button">查看全部</button>
        </div>
        {orderRows.map((row, index) => (
          <div className="order-row" key={row.id} style={{ animationDelay: `${index * 150}ms` }}>
            <div>
              <strong>{row.id}</strong>
              <span>{row.market}</span>
            </div>
            <b>{row.amount}</b>
            <em>{row.status}</em>
          </div>
        ))}
      </div>

    </div>
  );
}

const workflowSteps = [
  {
    key: "trial",
    label: "免费试用",
    metric: "15 天",
    title: "先体验真实功能，再决定是否续费",
    description: "顾问协助开通 15 天试用，先从小范围业务跑通，不急着做重投入。",
    checks: ["免费试用 15 天", "顾问协助开通", "好用再续费"],
  },
  {
    key: "connect",
    label: "店铺接入",
    metric: "软件",
    title: "把 Ozon 商品、订单、采购和库存接进一个工作台",
    description: "从现有店铺数据开始接入，逐步统一多店运营信息，减少来回切换后台。",
    checks: ["现有 Ozon 店铺接入", "多店数据统一", "经营信息可查"],
  },
  {
    key: "operate",
    label: "日常运营",
    metric: "一个界面",
    title: "选品、上架、采购和库存集中处理",
    description: "用一个工作台完成高频运营动作，关键价格、库存和活动仍可人工确认。",
    checks: ["选品与 1688 货源", "批量上架与采购", "库存活动和预警"],
  },
  {
    key: "profit",
    label: "利润复盘",
    metric: "看得见",
    title: "从成本看到利润，再决定下一步投入",
    description: "把采购、物流、平台费用和订单结果放在一起看，持续优化商品和经营动作。",
    checks: ["成本与余额汇总", "商品利润分析", "经营异常复盘"],
  },
];

export function WorkflowPanel() {
  return (
    <div className="workflow-steps-grid">
      {workflowSteps.map((step, index) => (
        <article className="workflow-step-card" key={step.key}>
          <div className="workflow-step-head">
            <span>0{index + 1}</span>
            <strong>{step.label}</strong>
            <em>{step.metric}</em>
          </div>
          <h3>{step.title}</h3>
          <p>{step.description}</p>
          <ul>
            {step.checks.map((check) => (
              <li key={check}><span />{check}</li>
            ))}
          </ul>
        </article>
      ))}
    </div>
  );
}
