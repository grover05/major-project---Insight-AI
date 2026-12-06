import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from nav import render_nav
render_nav(group_open=True)
import root_cause_tab
root_cause_tab.render()