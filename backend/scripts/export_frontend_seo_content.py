"""Export all static landing page content for frontend prerendering."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.content_hry import LANDING_PAGES as PROMO_PAGES
from app.content_hry import get_site_content as get_promo_content
from app.content_ozon import LANDING_PAGES as RECRUIT_PAGES
from app.content_ozon import get_site_content as get_recruit_content


def main() -> None:
    payload = {
        "promo": {
            slug: get_promo_content(landing=slug)
            for slug in PROMO_PAGES
        },
        "recruit": {
            slug: get_recruit_content(landing=slug)
            for slug in RECRUIT_PAGES
        },
    }
    target = ROOT / "frontend" / "seo-content.json"
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(target)


if __name__ == "__main__":
    main()
