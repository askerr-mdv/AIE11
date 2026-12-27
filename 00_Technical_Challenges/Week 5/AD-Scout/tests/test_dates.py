"""The page spells out months, and never mistakes an AD number for a date."""

import json
import shutil
import subprocess

import pytest

from agent_app.config import FRONTEND_DIR

CASES = {
    "As of 2026-02-17, AD 2023-20-11 applies.": "As of February 17, 2026, AD 2023-20-11 applies.",
    "powder production date 2022-05-24, checked": "powder production date May 24, 2022, checked",
    "(retrieved 2026-12-24T05:44:11Z).": "(retrieved December 24, 2026 at 05:44 UTC).",
    "Recorded 2026-02-17T08:00:00-05:00": "Recorded February 17, 2026 at 08:00 ET",
    # 2024-05-11 is a directive, not May 11, 2024.
    "AD 2024-05-11 took effect on 2024-04-11.": "AD 2024-05-11 took effect on April 11, 2024.",
    "ADs 2023-20-11, 2024-05-11 and 2025-26-04": "ADs 2023-20-11, 2024-05-11 and 2025-26-04",
    "2024-05-11: Applies": "2024-05-11: Applies",
    # A directive outside the collection is recognized by the words before it.
    "Airworthiness Directive 2020-12-05 isn't here": "Airworthiness Directive 2020-12-05 isn't here",
    # Links, serial numbers and part numbers stay exact.
    "https://www.govinfo.gov/content/pkg/FR-2023-10-30/html/": "https://www.govinfo.gov/content/pkg/FR-2023-10-30/html/",
    "ASB PW1000G-C-72-00-0214-00A-930A-D Issue 006": "ASB PW1000G-C-72-00-0214-00A-930A-D Issue 006",
    "already April 11, 2024": "already April 11, 2024",
}


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js to run the page code")
def test_dates_are_spelled_out_and_ad_numbers_are_not():
    script = (
        f"import {{ plainDates, formatDate, rememberDirectives }} from {json.dumps((FRONTEND_DIR / 'dates.js').as_uri())};"
        'rememberDirectives(["2023-20-11", "2024-05-11", "2025-26-04"]);'
        f'console.log(JSON.stringify([formatDate("2026-02-07"), ...{json.dumps(list(CASES))}.map(plainDates)]));'
    )
    done = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
    first, *changed = json.loads(done.stdout)
    assert first == "February 7, 2026"
    assert dict(zip(CASES, changed)) == CASES
