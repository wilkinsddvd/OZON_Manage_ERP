import {
  calculateProfit,
  recommendedSalePrice,
  toNumber,
  toPositiveNumber,
  type CostModel,
} from "./calculations";

function Money(props: { value: number }) {
  return <>¥ {props.value.toFixed(2)}</>;
}

export default function PricingTool(props: {
  model: CostModel;
  onChange: (patch: Partial<CostModel>) => void;
  onApply: (price: number) => void;
  onOpenShipping: () => void;
}) {
  const salePrice = recommendedSalePrice(props.model);
  const result = calculateProfit({
    ...props.model,
    sellingPrice: salePrice.toFixed(2),
  });
  const denominator =
    1 -
    (1 + toPositiveNumber(props.model.targetProfitRate) / 100) *
      ((toPositiveNumber(props.model.commissionRate) +
        toPositiveNumber(props.model.adsRate) +
        toPositiveNumber(props.model.otherCostRate) +
        toPositiveNumber(props.model.taxRate) +
        (props.model.lastMileMode === "rate"
          ? toPositiveNumber(props.model.lastMileRate)
          : 0)) /
        100);
  const strikethroughPrice =
    toPositiveNumber(props.model.strikethroughRate) >= 100
      ? 0
      : salePrice /
        (1 - toPositiveNumber(props.model.strikethroughRate) / 100);

  return (
    <section className="wb-page pricing-page">
      <header className="tool-hero pricing-hero">
        <div>
          <span>PRICING ENGINE</span>
          <h1>定价工具</h1>
          <p>
            按目标成本利润率反推人民币售价、卢布售价和划线价，并将结果同步到完整利润核算。
          </p>
        </div>
        <button type="button" onClick={props.onOpenShipping}>
          调整物流报价
        </button>
      </header>

      <div className="pricing-layout">
        <section className="pricing-form-card">
          <header className="tool-panel-head">
            <div>
              <span>COST & TARGET</span>
              <h2>成本与目标</h2>
            </div>
            <small>金额单位：人民币</small>
          </header>

          <div className="pricing-field-grid">
            <PriceField
              label="采购成本"
              value={props.model.purchasePrice}
              onChange={(value) => props.onChange({ purchasePrice: value })}
              unit="CNY"
            />
            <PriceField
              label="国内运费 + 贴单"
              value={props.model.domesticShipping}
              onChange={(value) => props.onChange({ domesticShipping: value })}
              unit="CNY"
            />
            <PriceField
              label="跨境物流"
              value={props.model.internationalShipping}
              onChange={(value) =>
                props.onChange({ internationalShipping: value })
              }
              unit="CNY"
            />
            <PriceField
              label="目标成本利润率"
              value={props.model.targetProfitRate}
              onChange={(value) => props.onChange({ targetProfitRate: value })}
              unit="%"
            />
            <PriceField
              label="佣金率"
              value={props.model.commissionRate}
              onChange={(value) => props.onChange({ commissionRate: value })}
              unit="%"
            />
            <PriceField
              label="广告费率"
              value={props.model.adsRate}
              onChange={(value) => props.onChange({ adsRate: value })}
              unit="%"
            />
            <PriceField
              label="其他费率"
              value={props.model.otherCostRate}
              onChange={(value) => props.onChange({ otherCostRate: value })}
              unit="%"
            />
            <PriceField
              label="增值税率"
              value={props.model.taxRate}
              onChange={(value) => props.onChange({ taxRate: value })}
              unit="%"
            />
            <PriceField
              label="汇率（1 CNY）"
              value={props.model.rubPerCny}
              onChange={(value) => props.onChange({ rubPerCny: value })}
              unit="RUB"
            />
            <PriceField
              label="划线折扣率"
              value={props.model.strikethroughRate}
              onChange={(value) => props.onChange({ strikethroughRate: value })}
              unit="%"
            />
          </div>

          <div className="last-mile-editor">
            <div className="tool-mode-switch">
              <button
                type="button"
                className={props.model.lastMileMode === "rate" ? "active" : ""}
                onClick={() => props.onChange({ lastMileMode: "rate" })}
              >
                比例尾程费
              </button>
              <button
                type="button"
                className={props.model.lastMileMode === "fixed" ? "active" : ""}
                onClick={() => props.onChange({ lastMileMode: "fixed" })}
              >
                固定尾程费
              </button>
            </div>
            {props.model.lastMileMode === "rate" ? (
              <PriceField
                label="尾程费比例"
                value={props.model.lastMileRate}
                onChange={(value) => props.onChange({ lastMileRate: value })}
                unit="%"
              />
            ) : (
              <PriceField
                label="固定尾程费"
                value={props.model.lastMileFixedRub}
                onChange={(value) =>
                  props.onChange({ lastMileFixedRub: value })
                }
                unit="RUB"
              />
            )}
          </div>
        </section>

        <aside className="pricing-result-card">
          <span>RECOMMENDED PRICE</span>
          <h2>建议售价</h2>
          <div className="pricing-main-price">
            <strong>
              <Money value={salePrice} />
            </strong>
            <span>₽ {(salePrice * toNumber(props.model.rubPerCny)).toFixed(2)}</span>
          </div>

          {salePrice <= 0 ? (
            <div className="pricing-solve-warning">
              当前费率组合无法得出有效售价，请降低目标利润率或浮动费率。
            </div>
          ) : (
            <>
              <div className="pricing-result-metrics">
                <div>
                  <span>预计利润</span>
                  <b>
                    <Money value={result.profit} />
                  </b>
                </div>
                <div>
                  <span>成本利润率</span>
                  <b>{result.costProfitRate.toFixed(2)}%</b>
                </div>
                <div>
                  <span>售价利润率</span>
                  <b>{result.salesMargin.toFixed(2)}%</b>
                </div>
                <div>
                  <span>划线价</span>
                  <b>
                    <Money value={strikethroughPrice} />
                  </b>
                </div>
              </div>
              <div className="pricing-cost-lines">
                <div>
                  <span>固定成本</span>
                  <b><Money value={result.fixedCost} /></b>
                </div>
                <div>
                  <span>佣金 + 广告</span>
                  <b><Money value={result.commission + result.ads} /></b>
                </div>
                <div>
                  <span>其他 + 税费</span>
                  <b><Money value={result.other + result.tax} /></b>
                </div>
                <div>
                  <span>尾程费</span>
                  <b><Money value={result.lastMile} /></b>
                </div>
                <div className="is-total">
                  <span>总成本</span>
                  <b><Money value={result.totalCost} /></b>
                </div>
              </div>
            </>
          )}

          <button
            className="tool-primary-button"
            type="button"
            disabled={salePrice <= 0}
            onClick={() => props.onApply(Number(salePrice.toFixed(2)))}
          >
            应用到利润计算器
          </button>
          <p className="tool-source-note">
            反推公式：
            P = (F + 尾程) × (1 + r) ÷ [1 − (1 + r) × 浮动费率]
            {denominator <= 0.000001
              ? "。当前分母不大于 0，无法求解。"
              : "。尾程费按 15–200₽ 范围自动收敛。"}
          </p>
        </aside>
      </div>
    </section>
  );
}

function PriceField(props: {
  label: string;
  value: string;
  unit: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="price-field">
      {props.label}
      <span>
        <input
          type="number"
          min="0"
          step="0.01"
          value={props.value}
          onChange={(event) => props.onChange(event.target.value)}
        />
        <i>{props.unit}</i>
      </span>
    </label>
  );
}
