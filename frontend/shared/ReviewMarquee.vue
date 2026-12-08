<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";

const storageKey = "ozon-review-marquee-closed";
const reviews = [
  {
    label: "软件没有问题",
    text: "多店铺和订单数据同时加载也很稳定，日常运营没有遇到异常中断。",
  },
  {
    label: "软件没有问题",
    text: "商品、价格和订单功能打开都很正常，长时间使用也没有发现问题。",
  },
  {
    label: "更新及时",
    text: "版本更新很及时，新功能上线后原有操作和设置也能继续正常使用。",
  },
  {
    label: "可用性高",
    text: "常用功能入口清楚，商品、订单和工具中心都能快速找到并使用。",
  },
  {
    label: "流畅轻量",
    text: "客户端占用不高，切换商品、订单和工具页面时一直比较流畅。",
  },
  {
    label: "流畅轻量",
    text: "后台长时间运行也很轻量，使用电脑处理其他工作不受影响。",
  },
  {
    label: "方便靠谱",
    text: "平台佣金、物流和经营工具集中在一起，日常查询和核对方便很多。",
  },
  {
    label: "方便靠谱",
    text: "数据和处理路径清楚，遇到异常时也容易找到对应功能，使用起来靠谱。",
  },
] as const;

function readClosed(): boolean {
  try {
    return window.sessionStorage.getItem(storageKey) === "1";
  } catch {
    return false;
  }
}

const closed = ref(readClosed());
const paused = ref(false);
const footerVisible = ref(false);
const activeIndex = ref(
  reviews.length
    ? Math.floor(Math.random() * reviews.length)
    : 0,
);
const activeReview = computed(() => reviews[activeIndex.value]);
const popupPosition = ref<{ left: number; top: number } | null>(null);
const dragging = ref(false);
let timer: number | null = null;
let activePointerId: number | null = null;
let footerObserver: IntersectionObserver | null = null;
let dragStart = {
  pointerX: 0,
  pointerY: 0,
  left: 0,
  top: 0,
  width: 0,
  height: 0,
};

onMounted(() => {
  timer = window.setInterval(() => {
    if (!closed.value && !paused.value) {
      activeIndex.value = (activeIndex.value + 1) % reviews.length;
    }
  }, 4200);

  const footer = document.querySelector(".site-footer");
  if (footer) {
    footerObserver = new IntersectionObserver(
      ([entry]) => {
        footerVisible.value = Boolean(entry?.isIntersecting);
      },
      { threshold: 0.05 },
    );
    footerObserver.observe(footer);
  }
});

onBeforeUnmount(() => {
  if (timer !== null) window.clearInterval(timer);
  footerObserver?.disconnect();
});

function closePopup() {
  closed.value = true;
  try {
    window.sessionStorage.setItem(storageKey, "1");
  } catch {
    // The popup can still close when browser storage is unavailable.
  }
}

function clamp(value: number, minimum: number, maximum: number) {
  return Math.min(Math.max(value, minimum), maximum);
}

function startDrag(event: PointerEvent) {
  if (
    event.button !== 0 ||
    (event.target as Element | null)?.closest("button")
  ) return;

  const popup = event.currentTarget as HTMLElement;
  const bounds = popup.getBoundingClientRect();
  activePointerId = event.pointerId;
  dragging.value = true;
  popupPosition.value = {
    left: bounds.left,
    top: bounds.top,
  };
  dragStart = {
    pointerX: event.clientX,
    pointerY: event.clientY,
    left: bounds.left,
    top: bounds.top,
    width: bounds.width,
    height: bounds.height,
  };
  popup.setPointerCapture(event.pointerId);
  event.preventDefault();
}

function moveDrag(event: PointerEvent) {
  if (!dragging.value || event.pointerId !== activePointerId) return;

  popupPosition.value = {
    left: clamp(
      dragStart.left + event.clientX - dragStart.pointerX,
      8,
      Math.max(8, window.innerWidth - dragStart.width - 8),
    ),
    top: clamp(
      dragStart.top + event.clientY - dragStart.pointerY,
      8,
      Math.max(8, window.innerHeight - dragStart.height - 8),
    ),
  };
}

function endDrag(event: PointerEvent) {
  if (activePointerId === null || event.pointerId !== activePointerId) return;

  activePointerId = null;
  dragging.value = false;
  const popup = event.currentTarget as HTMLElement;
  if (popup.hasPointerCapture(event.pointerId)) {
    popup.releasePointerCapture(event.pointerId);
  }
}
</script>

<template>
  <Transition name="review-popup">
    <aside
      v-if="!closed && !footerVisible"
      :class="{ dragging, 'has-position': popupPosition !== null }"
      class="review-marquee-popup"
      :style="popupPosition
        ? {
            left: `${popupPosition.left}px`,
            top: `${popupPosition.top}px`,
          }
        : undefined"
      aria-label="客户评价，可拖动"
      @mouseenter="paused = true"
      @mouseleave="paused = false"
      @pointerdown="startDrag"
      @pointermove="moveDrag"
      @pointerup="endDrag"
      @pointercancel="endDrag"
      @lostpointercapture="endDrag"
    >
      <button
        class="review-close"
        type="button"
        aria-label="关闭客户评价"
        @click="closePopup"
      >
        <i />
        <i />
      </button>

      <div class="review-single-stage" aria-live="polite">
        <Transition name="review-slide" mode="out-in">
          <article :key="activeIndex">
            <p>{{ activeReview.text }}</p>
          </article>
        </Transition>
      </div>
    </aside>
  </Transition>
</template>

<style scoped>
.review-marquee-popup {
  position: fixed;
  z-index: 90;
  left: 22px;
  bottom: 88px;
  width: min(430px, calc(100vw - 32px));
  overflow: hidden;
  border: 1px solid #d6e4f3;
  border-radius: 17px;
  color: #17324f;
  background:
    radial-gradient(circle at 0 0, rgba(76, 157, 255, 0.14), transparent 17rem),
    linear-gradient(145deg, #ffffff, #f2f8ff);
  box-shadow: 0 22px 65px rgba(26, 68, 116, 0.2);
  backdrop-filter: blur(16px);
  cursor: grab;
  touch-action: none;
}

.review-marquee-popup.has-position {
  bottom: auto;
}

.review-marquee-popup.dragging {
  cursor: grabbing;
  box-shadow: 0 27px 72px rgba(26, 68, 116, 0.27);
}

.review-close {
  position: absolute;
  z-index: 2;
  top: 11px;
  right: 11px;
  width: 29px;
  height: 29px;
  border: 1px solid #d5e2ef;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 4px 14px rgba(35, 74, 118, 0.08);
  cursor: pointer;
}

.review-close i {
  position: absolute;
  top: 13px;
  left: 8px;
  width: 13px;
  height: 1px;
  background: #4a627c;
}

.review-close i:first-child {
  transform: rotate(45deg);
}

.review-close i:last-child {
  transform: rotate(-45deg);
}

.review-single-stage {
  min-height: 158px;
  display: grid;
  place-items: stretch;
  overflow: hidden;
  padding: 11px;
}

.review-single-stage article {
  display: grid;
  align-content: center;
  gap: 7px;
  min-height: 108px;
  padding: 19px 48px 19px 18px;
  border: 1px solid #dbe7f4;
  border-radius: 11px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 9px 24px rgba(34, 73, 118, 0.06);
}

.review-single-stage article p {
  margin: 0;
  color: #324f6d;
  font-size: 16px;
  font-weight: 560;
  line-height: 1.64;
  letter-spacing: 0.004em;
}

.review-slide-enter-active,
.review-slide-leave-active {
  transition:
    opacity 240ms ease,
    transform 240ms ease;
}

.review-slide-enter-from {
  opacity: 0;
  transform: translateY(18px);
}

.review-slide-leave-to {
  opacity: 0;
  transform: translateY(-18px);
}

.review-popup-enter-active,
.review-popup-leave-active {
  transition: opacity 180ms ease;
}

.review-popup-enter-from,
.review-popup-leave-to {
  opacity: 0;
}

@media (max-width: 760px) {
  .review-marquee-popup {
    left: 12px;
    bottom: 74px;
    width: calc(100vw - 24px);
    max-width: 360px;
  }

  .review-single-stage {
    min-height: 158px;
    padding: 9px;
  }

  .review-single-stage article p {
    font-size: 15px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .review-slide-enter-active,
  .review-slide-leave-active,
  .review-popup-enter-active,
  .review-popup-leave-active {
    transition: none;
  }
}
</style>
