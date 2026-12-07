"""Server-side HTML rendering (no JavaScript, no external assets)."""
from __future__ import annotations

from html import escape

from .sources import Action

_ORDER = {"high": 0, "medium": 1, "low": 2}
_KIND_LABEL = {"approval": "Approval", "decision": "Decision", "apply": "Apply",
               "review": "Review", "blocker": "Blocker", "info": "Info"}

_CSS = """
:root{--bg:#f7f7f8;--fg:#1d1d1f;--muted:#6b6b75;--card:#fff;--line:#e4e4e8;--hi:#b42318;--md:#b54708;--lo:#027a48}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececf1;--muted:#a0a0ab;--card:#1d1d20;--line:#2e2e33;--hi:#f97066;--md:#fdb022;--lo:#32d583}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif}
main{max-width:1100px;margin:0 auto;padding:24px 16px}h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--muted);margin:0 0 20px}.err{border:1px solid var(--hi);color:var(--hi);padding:8px 12px;border-radius:8px;margin-bottom:12px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.p-high{color:var(--hi);font-weight:600}.p-medium{color:var(--md)}.p-low{color:var(--lo)}.muted{color:var(--muted);font-size:13px}
a{color:inherit}@media (max-width:700px){td:nth-child(5),th:nth-child(5){display:none}}
"""


def page(title: str, user: str, actions: list[Action], errors: list[str]) -> str:
    rows = []
    for a in sorted(actions, key=lambda x: (_ORDER.get(x.priority, 1), x.since or "9999")):
        name = f'<a href="{escape(a.link)}">{escape(a.title)}</a>' if a.link else escape(a.title)
        detail = f'<div class="muted">{escape(a.detail)}</div>' if a.detail else ""
        rows.append(
            f'<tr><td class="p-{escape(a.priority)}">{escape(a.priority)}</td>'
            f'<td>{escape(_KIND_LABEL.get(a.kind, a.kind))}</td>'
            f'<td>{name}{detail}</td><td>{escape(a.blocks)}</td>'
            f'<td>{escape(a.scope)}</td><td>{escape(a.since)}</td></tr>')
    body = "\n".join(rows) or '<tr><td colspan="6" class="muted">Nothing is waiting for you.</td></tr>'
    errs = "".join(f'<div class="err">{escape(e)}</div>' for e in errors)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title>
<style>{_CSS}</style></head><body><main>
<h1>{escape(title)}</h1><p class="sub">{len(actions)} item(s) waiting for a person · signed in as {escape(user)}</p>
{errs}<table><thead><tr><th>Priority</th><th>Type</th><th>Action</th><th>Blocks</th><th>Scope</th><th>Since</th></tr></thead>
<tbody>{body}</tbody></table></main></body></html>"""
