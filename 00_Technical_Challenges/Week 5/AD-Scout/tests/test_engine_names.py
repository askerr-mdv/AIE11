"""The page must send the engine the person typed, however they wrote its name."""

import json
import shutil
import subprocess

import pytest

from agent_app.config import FRONTEND_DIR

RECOGNIZED = {
    "screen engine 10": "screen ENG-010",
    "Screen Engine 010": "Screen ENG-010",
    "screen engine10": "screen ENG-010",
    "screen engine-10": "screen ENG-010",
    "screen engine_10": "screen ENG-010",
    "screen engine #10": "screen ENG-010",
    "screen engine no. 10": "screen ENG-010",
    "screen engine number 10": "screen ENG-010",
    "screen engine: 10": "screen ENG-010",
    "screen eng 10": "screen ENG-010",
    "screen ENG10": "screen ENG-010",
    "screen eng-010": "screen ENG-010",
    "screen engine ENG-010": "screen engine ENG-010",
    "screen engine ten": "screen ENG-010",
    "What about engine 4?": "What about ENG-004?",
    "Is engine 5's hub listed?": "Is ENG-005's hub listed?",
    "Use ENG-005-v2.": "Use ENG-005-v2.",
    "Compare engine 4 and engine 10": "Compare ENG-004 and ENG-010",
    "screen engine 99": "screen ENG-099",
}
LEFT_ALONE = [
    "Which directives apply to this engine?",
    "Inspect the engine 10 days after the visit",
    "Has the engine 5,000 cycles left?",
    "Has this engine 100 FCs since the scan?",
    "Is this engine 80% through its limit?",
    "Does the engine one-time inspection count?",
    "Was the engine 08:00 record used?",
    "Does AD 2024-05-11 apply to the engine 2024-05-11?",
    "Is the PW1133G-JM engine covered?",
    "Check part 30G4008 on the engine",
]


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js to run the page code")
def test_engine_names_are_standardized():
    cases = RECOGNIZED | {text: text for text in LEFT_ALONE}
    script = (
        f"import {{ standardEngineNames }} from {json.dumps((FRONTEND_DIR / 'engine-names.js').as_uri())};"
        f"console.log(JSON.stringify({json.dumps(list(cases))}.map(standardEngineNames)));"
    )
    done = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
    assert dict(zip(cases, json.loads(done.stdout))) == cases
