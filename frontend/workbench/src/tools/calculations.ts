export type LastMileMode = "rate" | "fixed";

export interface CostModel {
  purchasePrice: string;
  domesticShipping: string;
  internationalShipping: string;
  commissionRate: string;
  adsRate: string;
  otherCostRate: string;
  taxRate: string;
  rubPerCny: string;
  sellingPrice: string;
  targetProfitRate: string;
  strikethroughRate: string;
  lastMileMode: LastMileMode;
  lastMileRate: string;
  lastMileFixedRub: string;
}

export interface ProfitBreakdown {
  fixedCost: number;
  commission: number;
  ads: number;
  other: number;
  tax: number;
  lastMile: number;
  totalCost: number;
  profit: number;
  costProfitRate: number;
  salesMargin: number;
  salePriceRub: number;
}

const LAST_MILE_MIN_RUB = 15;
const LAST_MILE_MAX_RUB = 200;

export function toNumber(value: string | number): number {
  const number = Number(value);
  return Number.isFinite(number) ? number : 0;
}

export function toPositiveNumber(value: string | number): number {
  return Math.max(0, toNumber(value));
}

export function lastMileFeeCny(
  salePriceCny: number,
  rubPerCny: number,
  mode: LastMileMode,
  ratePercent: number,
  fixedRub: number,
): number {
  if (rubPerCny <= 0) return 0;
  if (mode === "fixed") {
    return Math.min(
      LAST_MILE_MAX_RUB,
      Math.max(LAST_MILE_MIN_RUB, fixedRub),
    ) / rubPerCny;
  }
  const rawRub = salePriceCny * rubPerCny * (ratePercent / 100);
  return (
    Math.min(LAST_MILE_MAX_RUB, Math.max(LAST_MILE_MIN_RUB, rawRub)) /
    rubPerCny
  );
}

export function calculateProfit(model: CostModel): ProfitBreakdown {
  const fixedCost =
    toPositiveNumber(model.purchasePrice) +
    toPositiveNumber(model.domesticShipping) +
    toPositiveNumber(model.internationalShipping);
  const salePrice = toPositiveNumber(model.sellingPrice);
  const rubPerCny = Math.max(0.000001, toPositiveNumber(model.rubPerCny));
  const commission =
    salePrice * (toPositiveNumber(model.commissionRate) / 100);
  const ads = salePrice * (toPositiveNumber(model.adsRate) / 100);
  const other = salePrice * (toPositiveNumber(model.otherCostRate) / 100);
  const tax = salePrice * (toPositiveNumber(model.taxRate) / 100);
  const lastMile = lastMileFeeCny(
    salePrice,
    rubPerCny,
    model.lastMileMode,
    toPositiveNumber(model.lastMileRate),
    toPositiveNumber(model.lastMileFixedRub),
  );
  const totalCost = fixedCost + commission + ads + other + tax + lastMile;
  const profit = salePrice - totalCost;
  return {
    fixedCost,
    commission,
    ads,
    other,
    tax,
    lastMile,
    totalCost,
    profit,
    costProfitRate: totalCost > 0 ? (profit / totalCost) * 100 : 0,
    salesMargin: salePrice > 0 ? (profit / salePrice) * 100 : 0,
    salePriceRub: salePrice * rubPerCny,
  };
}

export function recommendedSalePrice(model: CostModel): number {
  const fixedCost =
    toPositiveNumber(model.purchasePrice) +
    toPositiveNumber(model.domesticShipping) +
    toPositiveNumber(model.internationalShipping);
  const rubPerCny = Math.max(0.000001, toPositiveNumber(model.rubPerCny));
  const targetRate = toPositiveNumber(model.targetProfitRate) / 100;
  const variableRate =
    (toPositiveNumber(model.commissionRate) +
      toPositiveNumber(model.adsRate) +
      toPositiveNumber(model.otherCostRate) +
      toPositiveNumber(model.taxRate)) /
    100;
  const baseDenominator = 1 - (1 + targetRate) * variableRate;
  const solve = (extraCost: number, extraVariableRate = 0) => {
    const denominator =
      1 - (1 + targetRate) * (variableRate + extraVariableRate);
    if (denominator <= 0.000001) return 0;
    return ((fixedCost + extraCost) * (1 + targetRate)) / denominator;
  };

  if (model.lastMileMode === "fixed") {
    const fixedLastMile =
      Math.min(
        LAST_MILE_MAX_RUB,
        Math.max(
          LAST_MILE_MIN_RUB,
          toPositiveNumber(model.lastMileFixedRub),
        ),
      ) / rubPerCny;
    return solve(fixedLastMile);
  }

  if (baseDenominator <= 0.000001) return 0;
  const lastMileRate = toPositiveNumber(model.lastMileRate) / 100;
  const middle = solve(0, lastMileRate);
  const middleRub = middle * rubPerCny * lastMileRate;
  if (
    middle > 0 &&
    middleRub >= LAST_MILE_MIN_RUB &&
    middleRub <= LAST_MILE_MAX_RUB
  ) {
    return middle;
  }
  const floor = solve(LAST_MILE_MIN_RUB / rubPerCny);
  const floorRub = floor * rubPerCny * lastMileRate;
  if (floor > 0 && floorRub < LAST_MILE_MIN_RUB) return floor;
  const cap = solve(LAST_MILE_MAX_RUB / rubPerCny);
  const capRub = cap * rubPerCny * lastMileRate;
  if (cap > 0 && capRub > LAST_MILE_MAX_RUB) return cap;
  return 0;
}

export function commissionTierForRub(salePriceRub: number): 0 | 1 | 2 {
  if (salePriceRub <= 1500) return 0;
  if (salePriceRub <= 5000) return 1;
  return 2;
}
