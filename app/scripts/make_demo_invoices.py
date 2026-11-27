"""Generate the demo invoice PDFs. From app/:  python -m scripts.make_demo_invoices [output_dir]"""

import sys
from pathlib import Path

from gateway.demo_data import make_all

if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else ".entoli/demo_invoices")
    for name, path in make_all(target).items():
        print(f"{name}: {path}")
