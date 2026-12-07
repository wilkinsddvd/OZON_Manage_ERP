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
    label: "Ozon 商品机会",
    value: 7210,
    change: "+23.8%",
    points: "0,132 48,117 96,124 144,88 192,96 240,58 288,72 336,38 384,48 432,20",
  },
  gmv: {
    label: "合作项目订单",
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
  { id: "OZ-53108", market: "1688 货源 · 毛利", amount: "3 个机会", status: "待确认" },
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
    <div className="dash-shell" aria-label="Ozon管家合作伙伴工作台">
      <div className="dash-glow" />
      <div className="dash-topbar">
        <div>
          <span className="eyebrow">OZON PARTNER WORKSPACE</span>
          <h3>Ozon 自动化运营工作台</h3>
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
          <span className="order-live-title"><i /> 合作项目动态</span>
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
    key: "source",
    label: "业务接入",
    metric: "功能展示",
    title: "先确认产品能力与合作资源是否匹配",
    description: "围绕客户资源、Ozon 店铺、供应链和团队基础，展示选品、上架、采购、库存和利润模块。",
    checks: ["合作资源诊断", "产品模块展示", "交付边界确认"],
  },
  {
    key: "selection",
    label: "选品与货源",
    metric: "Ozon × 1688",
    title: "把 Ozon 商品机会与 1688 货源、毛利连接起来",
    description: "按类目、销量、价格和物流规则筛选商品，再匹配 1688 同款货源与采购成本，核算目标毛利。",
    checks: ["Ozon 商品扫描", "1688 同款匹配", "成本与毛利核算"],
  },
  {
    key: "order",
    label: "上架与采购",
    metric: "批量执行",
    title: "把商品上架、价格库存、订单采购进入标准流程",
    description: "用桌面端完成批量上架、多店商品管理、活动库存操作，并把 Ozon 订单关联到国内采购和物流记录。",
    checks: ["批量上架与模板", "多店商品与活动", "订单采购与贴单"],
  },
  {
    key: "review",
    label: "全程陪跑",
    metric: "持续经营",
    title: "用利润和经营数据持续优化合作业务",
    description: "服务团队与合作伙伴复盘商品、订单、采购、库存和利润结果，把有效方法沉淀成可复制的运营流程。",
    checks: ["阶段经营复盘", "运营规则优化", "交付方法沉淀"],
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
