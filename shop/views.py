import json

from django.shortcuts import render

from .cases import CASES, with_cursor
from .management.commands.benchmark import RESULTS


def home(request):
    """Show the saved benchmark, with a button to time both versions live."""
    saved = json.loads(RESULTS.read_text()) if RESULTS.exists() else {"cases": {}}
    rows = []
    for case in CASES:
        result = saved["cases"].get(case.key)
        if result:
            slow, fixed = result["slow"], result["fixed"]
            result = {
                "slow": slow,
                "fixed": fixed,
                "times": round(slow["ms"] / fixed["ms"]) if fixed["ms"] else None,
                "width": max(100 * fixed["ms"] / slow["ms"], 0.4) if slow["ms"] else 100,
            }
        rows.append({"case": case, "result": result, "fixed_url": with_cursor(case)})
    sizes = ", ".join(f"{count:,} {name}" for name, count in saved.get("rows", {}).items())
    return render(request, "shop/home.html", {"rows": rows, "saved": saved, "sizes": sizes})
