export interface AutoSectionScrollOptions {
  intervalMs?: number;
  sectionSelector?: string;
}

export function startSectionAutoScroll(
  options: AutoSectionScrollOptions = {},
): () => void {
  if (
    window.location.hash ||
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  ) {
    return () => undefined;
  }

  const intervalMs = options.intervalMs ?? 10_000;
  const sectionSelector = options.sectionSelector ?? "main > section";
  let timer: number | null = null;
  let stopped = false;

  const clearTimer = () => {
    if (timer !== null) {
      window.clearTimeout(timer);
      timer = null;
    }
  };

  const stop = () => {
    if (stopped) return;
    stopped = true;
    clearTimer();
    window.removeEventListener("pointerdown", stop);
    window.removeEventListener("wheel", stop);
    window.removeEventListener("touchstart", stop);
    window.removeEventListener("keydown", stop);
    document.removeEventListener("visibilitychange", handleVisibilityChange);
  };

  const scheduleNext = () => {
    clearTimer();
    if (stopped || document.hidden) return;
    timer = window.setTimeout(scrollToNextSection, intervalMs);
  };

  const scrollToNextSection = () => {
    timer = null;
    if (stopped) return;
    if (document.hidden) {
      scheduleNext();
      return;
    }
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      stop();
      return;
    }

    const currentY = window.scrollY;
    const maximumY = Math.max(
      0,
      document.documentElement.scrollHeight - window.innerHeight,
    );
    if (currentY >= maximumY - 4) {
      stop();
      return;
    }

    const headerHeight =
      document.querySelector<HTMLElement>(".site-header")?.offsetHeight ?? 76;
    const sections = Array.from(
      document.querySelectorAll<HTMLElement>(sectionSelector),
    );
    const nextSection = sections.find((section) => {
      const top =
        window.scrollY + section.getBoundingClientRect().top - headerHeight - 20;
      return top > currentY + 16;
    });

    if (!nextSection) {
      stop();
      return;
    }

    const sectionTop = Math.max(
      0,
      window.scrollY +
        nextSection.getBoundingClientRect().top -
        headerHeight -
        20,
    );
    const mobileStep = Math.max(320, window.innerHeight * 0.72);
    const destination = Math.min(
      maximumY,
      window.innerWidth <= 760
        ? Math.min(sectionTop, currentY + mobileStep)
        : sectionTop,
    );

    window.scrollTo({
      top: Math.max(currentY + 1, destination),
      behavior: "smooth",
    });

    if (
      nextSection.id === "contact" &&
      (destination >= sectionTop - 4 || destination >= maximumY - 4)
    ) {
      stop();
      return;
    }

    scheduleNext();
  };

  function handleVisibilityChange() {
    if (stopped) return;
    if (document.hidden) {
      clearTimer();
    } else {
      scheduleNext();
    }
  }

  window.addEventListener("pointerdown", stop, { passive: true });
  window.addEventListener("wheel", stop, { passive: true });
  window.addEventListener("touchstart", stop, { passive: true });
  window.addEventListener("keydown", stop);
  document.addEventListener("visibilitychange", handleVisibilityChange);
  scheduleNext();

  return stop;
}
