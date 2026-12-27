"""Print Claude's final message from the claude-code-action execution log (the action hides it by default).
Usage: python ci/claude_report.py <execution_file>   -> to the log and the run summary."""

import json
import os
import sys
from pathlib import Path

p = (
    Path(sys.argv[1])
    if len(sys.argv) > 1 and sys.argv[1]
    else Path('/home/runner/work/_temp/claude-execution-output.json')
)
if not p.exists():
    sys.exit(f'no execution log at {p}')
data = json.loads(p.read_text(encoding='utf-8'))
items = data if isinstance(data, list) else [data]
res = next((x for x in reversed(items) if isinstance(x, dict) and x.get('type') == 'result'), {})
text = res.get('result') or '(no final message)'
info = f'turns {res.get("num_turns")}, {res.get("duration_ms", 0) / 60000:.1f} min, error={res.get("is_error")}'
print(f'Claude ({info}):\n{text}')
out = os.environ.get('GITHUB_STEP_SUMMARY')
if out:
    with open(out, 'a', encoding='utf-8') as f:
        f.write(f"### Claude's report\n_{info}_\n\n{text}\n\n")
