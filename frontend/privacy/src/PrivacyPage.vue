<script setup lang="ts">
const operatorName = String(
  import.meta.env.VITE_OPERATOR_NAME || "青岛花若印贸易有限公司",
).trim();
const contactEmail = String(
  import.meta.env.VITE_CONTACT_EMAIL || "3366948@qq.com",
).trim();
const contactPhone = String(
  import.meta.env.VITE_CONTACT_PHONE || "15265252913",
).trim();
const icpNumber = String(import.meta.env.VITE_ICP_NUMBER || "").trim();
const publicSecurityNumber = String(
  import.meta.env.VITE_PUBLIC_SECURITY_NUMBER || "",
).trim();
const lastUpdated = String(
  import.meta.env.VITE_PRIVACY_LAST_UPDATED || "2026-12-04",
).trim();
const policyVersion = String(
  import.meta.env.VITE_PRIVACY_VERSION || "2026-12-04",
).trim();
const retentionDays = String(
  import.meta.env.VITE_DATA_RETENTION_DAYS || "180",
).trim();
</script>

<template>
  <main class="privacy-shell">
    <header>
      <a class="privacy-brand" href="/promo/">
        <span class="privacy-brand-mark">O</span>
        <span class="privacy-brand-copy">
          <strong>Ozon管家</strong>
          <small>PRIVACY CENTER</small>
        </span>
      </a>
      <nav class="privacy-nav">
        <a href="/promo/">推广页面</a>
        <a href="/recruit/">招商页面</a>
        <a href="/workbench/">工作台</a>
      </nav>
    </header>

    <div class="privacy-layout">
      <aside class="privacy-toc" aria-label="隐私政策目录">
        <span>CONTENTS</span>
        <strong>政策目录</strong>
        <nav>
          <a href="#scope">01 适用范围</a>
          <a href="#data">02 收集的信息</a>
          <a href="#purpose">03 使用目的</a>
          <a href="#third-party">04 第三方与广告</a>
          <a href="#cookies">05 Cookie 与存储</a>
          <a href="#retention">06 保存与安全</a>
          <a href="#rights">07 你的权利</a>
          <a href="#minors">08 未成年人保护</a>
          <a href="#updates">09 政策更新</a>
          <a href="#contact">10 联系我们</a>
        </nav>
      </aside>

      <article>
        <header class="privacy-article-head">
          <p class="eyebrow">PRIVACY & COMPLIANCE</p>
          <h1>隐私政策</h1>
          <p class="privacy-lead">
            我们按照合法、正当、必要和诚信原则处理你主动提交的信息。本页面说明信息范围、使用目的、保存期限和你的权利。
          </p>
          <div class="privacy-meta">
            <div><span>运营主体</span><strong>{{ operatorName }}</strong></div>
            <div><span>更新日期</span><strong>{{ lastUpdated }}</strong></div>
            <div><span>政策版本</span><strong>{{ policyVersion }}</strong></div>
          </div>
        </header>

      <section id="scope">
        <h2><i>01</i>适用范围</h2>
        <p>
          本政策适用于 {{ operatorName }} 运营的 Ozon管家推广页面、招商页面、在线咨询和
          客户线索管理服务。我们按照合法、正当、必要和诚信原则处理你主动提交的信息。
        </p>
      </section>

      <section id="data">
        <h2><i>02</i>我们收集的信息</h2>
        <ul>
          <li>你主动填写的姓名、公司名称、电话或微信、邮箱、目标市场、合作方向和需求说明。</li>
          <li>为处理咨询所必要的同意时间、隐私政策版本和沟通记录。</li>
          <li>为改进推广效果而记录的页面地址、搜索关键词、UTM 参数和百度点击标识 <code>bd_vid</code>。</li>
          <li>为安全防护而生成的 IP 哈希、提交频率和异常请求记录；我们不直接在前台展示原始 IP。</li>
        </ul>
        <p>请勿在需求说明中提交身份证号、银行卡号、账号密码等与服务无关的敏感信息。</p>
      </section>

      <section id="purpose">
        <h2><i>03</i>使用目的</h2>
        <ul>
          <li>联系你、核验需求并提供产品或招商合作说明。</li>
          <li>安排顾问跟进、售后沟通和必要的服务记录。</li>
          <li>统计页面访问、咨询来源和广告转化效果，改进内容与投放。</li>
          <li>防止恶意提交、滥用接口并保障系统安全。</li>
        </ul>
      </section>

      <section id="third-party">
        <h2><i>04</i>第三方与广告转化</h2>
        <p>
          当你通过百度广告访问并提交表单时，我们可能向百度推广平台回传页面点击标识、转化类型和
          转化时间，用于广告效果统计和优化。回传信息不包含你在表单中填写的电话、微信或邮箱。
        </p>
        <p>
          我们可能使用云服务器、数据库、日志和消息通知服务处理业务数据。除法律法规要求、
          获得你的单独同意或为实现上述服务所必要外，我们不会向无关第三方提供你的个人信息。
        </p>
      </section>

      <section id="cookies">
        <h2><i>05</i>Cookie 与本地存储</h2>
        <p>
          公开页面当前不设置广告 Cookie。管理后台会使用必要的、带 HttpOnly 属性的登录会话
          Cookie；该 Cookie 仅用于身份验证，不用于向你投放广告。你可以在浏览器中删除 Cookie，
          但删除后需要重新登录管理后台。
        </p>
      </section>

      <section id="retention">
        <h2><i>06</i>保存期限与安全措施</h2>
        <p>
          未成交咨询信息原则上保存不超过 {{ retentionDays }} 天。成交、合同、财务或法律义务
          所需的信息，可能按照适用法律和业务所必需的期限保存。超过期限后，我们将删除或匿名化处理。
        </p>
        <p>
          我们通过访问权限控制、密码哈希、HTTPS、限流、操作日志和备份等措施保护信息安全。
          互联网环境不存在绝对安全，请妥善保护自己的设备和账号。
        </p>
      </section>

      <section id="rights">
        <h2><i>07</i>你的权利</h2>
        <p>
          你可以联系 {{ operatorName }} 查询、更正、复制或删除你提交的信息，撤回同意，
          或要求停止营销联系。我们会在核验身份后依法处理。
        </p>
        <p v-if="contactEmail">
          隐私请求邮箱：<a :href="`mailto:${contactEmail}`">{{ contactEmail }}</a>
        </p>
        <p v-if="contactPhone">
          联系电话：<a :href="`tel:${contactPhone}`">{{ contactPhone }}</a>
        </p>
      </section>

      <section id="minors">
        <h2><i>08</i>未成年人保护</h2>
        <p>
          本服务面向跨境电商经营者和企业客户。未满十四周岁的未成年人不应自行提交个人信息；
          如确需处理，应由监护人阅读本政策并作出同意。
        </p>
      </section>

      <section id="updates">
        <h2><i>09</i>政策更新</h2>
        <p>
          当处理目的、信息类型或第三方接入方式发生重大变化时，我们会更新本政策并重新取得
          必要同意。最新版本始终在本页面展示。
        </p>
      </section>

      <section id="contact">
        <h2><i>10</i>联系我们</h2>
        <p>
          如对本政策或个人信息处理有疑问、投诉或删除请求，请联系 {{ operatorName }}。
          如涉及违法或重大权益影响，你也可以向有关监管部门投诉或举报。
        </p>
        <p v-if="contactEmail">
          联系邮箱：<a :href="`mailto:${contactEmail}`">{{ contactEmail }}</a>
        </p>
        <p v-if="contactPhone">
          联系电话：<a :href="`tel:${contactPhone}`">{{ contactPhone }}</a>
        </p>
      </section>

      <footer class="privacy-footer">
        <strong>© 2026 Ozon管家</strong>
        <a href="/promo/">返回推广页面</a>
        <a href="/recruit/">返回招商页面</a>
        <span v-if="icpNumber">
          <a href="https://beian.miit.gov.cn/" target="_blank" rel="noopener">{{ icpNumber }}</a>
        </span>
        <span v-if="publicSecurityNumber">{{ publicSecurityNumber }}</span>
      </footer>
      </article>
    </div>
  </main>
</template>
