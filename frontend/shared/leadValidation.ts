export type LeadField =
  | "name"
  | "company"
  | "phone"
  | "email"
  | "market"
  | "teamType"
  | "solution"
  | "message"
  | "consent";

export interface LeadFormValues {
  name: string;
  company: string;
  phone: string;
  email: string;
  market: string;
  teamType: string;
  solution: string;
  message: string;
  consent: boolean;
}

export type LeadFormErrors = Partial<Record<LeadField, string>>;

const NAME_MIN = 2;
const COMPANY_MIN = 2;
const MESSAGE_MIN = 10;
const MESSAGE_MAX = 1200;
const EMAIL_MAX = 254;

function clean(value: string): string {
  return value.replace(/\s+/g, " ").trim();
}

function hasLetter(value: string): boolean {
  return /[\p{L}]/u.test(value);
}

function isEmail(value: string): boolean {
  if (value.length > EMAIL_MAX || value.includes("..")) return false;
  return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/u.test(value);
}

function isPhoneOrWechat(value: string): boolean {
  const compact = value.replace(/[\s()-]/g, "");
  const mainlandMobile = /^1[3-9]\d{9}$/;
  const internationalPhone = /^\+[1-9]\d{6,14}$/;
  const mainlandLandline = /^0\d{9,11}$/;
  const wechatId = /^[A-Za-z][-_A-Za-z0-9]{5,19}$/;
  return (
    mainlandMobile.test(compact) ||
    internationalPhone.test(compact) ||
    mainlandLandline.test(compact) ||
    wechatId.test(compact)
  );
}

export function normalizeLeadForm(values: LeadFormValues): LeadFormValues {
  return {
    name: clean(values.name),
    company: clean(values.company),
    phone: clean(values.phone),
    email: clean(values.email).toLowerCase(),
    market: clean(values.market),
    teamType: clean(values.teamType),
    solution: clean(values.solution),
    message: values.message.trim(),
    consent: Boolean(values.consent),
  };
}

export function validateLeadForm(values: LeadFormValues): LeadFormErrors {
  const normalized = normalizeLeadForm(values);
  const errors: LeadFormErrors = {};
  const nameLength = [...normalized.name].length;
  const companyLength = [...normalized.company].length;

  if (!normalized.name) {
    errors.name = "请填写姓名或称呼";
  } else if (nameLength < NAME_MIN || nameLength > 80) {
    errors.name = "姓名或称呼需为 2 至 80 个字符";
  } else if (!hasLetter(normalized.name)) {
    errors.name = "姓名或称呼至少需要包含一个文字";
  }

  if (!normalized.company) {
    errors.company = "请填写公司或团队名称";
  } else if (companyLength < COMPANY_MIN || companyLength > 160) {
    errors.company = "公司或团队名称需为 2 至 160 个字符";
  } else if (!hasLetter(normalized.company)) {
    errors.company = "公司或团队名称至少需要包含一个文字";
  }

  if (!normalized.phone) {
    errors.phone = "请填写手机号、座机号或微信号";
  } else if (!isPhoneOrWechat(normalized.phone)) {
    errors.phone = "请输入有效的中国手机号、+国际号码、座机号或微信号";
  }

  if (normalized.email && !isEmail(normalized.email)) {
    errors.email = "请输入有效邮箱，例如 name@company.com";
  }

  if (!normalized.market) errors.market = "请选择主要市场";
  if (!normalized.teamType) errors.teamType = "请选择团队类型";
  if (!normalized.solution) errors.solution = "请选择合作方向";

  if (normalized.message) {
    const messageLength = [...normalized.message].length;
    if (messageLength < MESSAGE_MIN) {
      errors.message = `需求说明至少填写 ${MESSAGE_MIN} 个字符`;
    } else if (messageLength > MESSAGE_MAX) {
      errors.message = `需求说明不能超过 ${MESSAGE_MAX} 个字符`;
    }
  }

  if (!normalized.consent) {
    errors.consent = "请阅读并同意隐私政策后再提交";
  }

  return errors;
}

export function firstLeadError(errors: LeadFormErrors): LeadField | null {
  const order: LeadField[] = [
    "name",
    "company",
    "phone",
    "email",
    "market",
    "teamType",
    "solution",
    "message",
    "consent",
  ];
  return order.find((field) => Boolean(errors[field])) ?? null;
}
