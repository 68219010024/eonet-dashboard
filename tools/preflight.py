"""ตรวจก่อนขึ้นเว็บ: ไลบรารีครบไหม และทุกหน้าเปิดได้ทั้งโหมดสว่างและมืด

python tools/preflight.py      (ใช้ข้อมูลทดสอบใน tools/fake_sample อัตโนมัติ ไม่ต้องต่อเน็ต)
"""
import importlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
os.environ.setdefault("EONET_FIXTURE", "tools/fake_sample")

import logging  # noqa: E402

logging.getLogger("streamlit").setLevel(logging.ERROR)
ok = True
for lib in ["streamlit", "pandas", "numpy", "plotly", "requests", "xlsxwriter"]:
    try:
        m = importlib.import_module(lib)
        print(f"[ผ่าน] {lib} {getattr(m, '__version__', '')}")
    except ImportError:
        print(f"[ไม่ผ่าน] ยังไม่ได้ติดตั้ง {lib} (pip install -r requirements.txt)")
        ok = False
if not ok:
    sys.exit(1)

from streamlit.testing.v1 import AppTest  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
from test_nav import PAGES  # noqa: E402

bad = 0
for mode in ["light", "dark"]:
    for name, fname in PAGES:
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
        at.session_state["_raise"] = True
        at.session_state["mode"] = mode
        at.run()
        if fname != "01_home.py":
            at.switch_page(f"views/{fname}")
            at.run()
        errs = [e.value for e in at.exception] + [e.value for e in at.error]
        if errs:
            bad += 1
            print(f"[ไม่ผ่าน] {name} ({mode}): {str(errs[0])[:200]}")
        else:
            print(f"[ผ่าน] {name} ({mode})")
print("สรุป:", "ทุกหน้าเปิดได้" if not bad else f"มี {bad} หน้าที่มีปัญหา")
sys.exit(1 if bad else 0)
