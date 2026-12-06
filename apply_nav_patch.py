"""One-time helper: adds the shared sidebar navigation to the existing pages.

Run from the project root (the folder that contains app.py):

    python apply_nav_patch.py

For each page it inserts two lines right after st.set_page_config(...):
    from nav import render_nav
    render_nav()                    (render_nav(group_open=True) on the investigation pages)
Safe to run twice: files that already call render_nav are skipped. Nothing else in the files is touched.
Undo with:  git checkout -- app.py pages
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGETS = {
    "app.py": "render_nav()",
    "pages/1_Delivery_Investigation.py": "render_nav(group_open=True)",
    "pages/1_Root_Cause_and_Fixes.py": "render_nav(group_open=True)",
    "pages/2_Repeat_Purchase.py": "render_nav(group_open=True)",
    "pages/3_Low_Review_Drivers.py": "render_nav(group_open=True)",
    "pages/4_Freight_Impact.py": "render_nav(group_open=True)",
    "pages/5_Seller_Performance.py": "render_nav(group_open=True)",
}


def insertion_line(src: str):
    """1-based line number AFTER which to insert, or None."""
    tree = ast.parse(src)
    for node in tree.body:                      # st.set_page_config(...) (may span several lines)
        if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and getattr(node.value.func, "attr", "") == "set_page_config"):
            return node.end_lineno
    for node in tree.body:                      # the Root Cause wrapper has no set_page_config: use sys.path.insert
        if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and getattr(node.value.func, "attr", "") == "insert"):
            return node.end_lineno
    return None


def main():
    for rel, call in TARGETS.items():
        path = ROOT / rel
        if not path.exists():
            print(f"skip   {rel} (not found)")
            continue
        src = path.read_text(encoding="utf-8")
        if "render_nav" in src:
            print(f"ok     {rel} (already patched)")
            continue
        at = insertion_line(src)
        if at is None:
            print(f"MANUAL {rel}: add these two lines after st.set_page_config(...):\n"
                  f"         from nav import render_nav\n         {call}")
            continue
        lines = src.split("\n")
        lines[at:at] = ["from nav import render_nav", call]
        path.write_text("\n".join(lines), encoding="utf-8")
        print(f"patched {rel} (after line {at})")


if __name__ == "__main__":
    main()
