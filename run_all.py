"""Run the full pipeline: data generation, SQL summaries, loss analysis, figures."""

import subprocess
import sys

STEPS = [
    "src/generate_data.py",
    "src/build_database.py",
    "src/exposure_analysis.py",
    "src/make_figures.py",
]

for step in STEPS:
    print(f"\n=== {step} ===")
    result = subprocess.run([sys.executable, step])
    if result.returncode != 0:
        sys.exit(result.returncode)

print("\nPipeline finished. Results are in outputs/.")
