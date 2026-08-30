import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def run_command(command):
    print("\n" + "=" * 70)
    print("RUNNING:", " ".join(command))
    print("=" * 70)

    result = subprocess.run(command, cwd=ROOT)

    if result.returncode != 0:
        print("\nPipeline step failed.")
        sys.exit(result.returncode)


print("""
==============================================================
             HIMALAYAN SHIELD AI
             GLOF EARLY WARNING PIPELINE
==============================================================
""")

# Person 2: Satellite / GIS / Weather
run_command([
    sys.executable,
    "-m",
    "satellite.member2_pipeline"
])

# Person 1 + Person 2 integration
run_command([
    sys.executable,
    os.path.join("ml", "src", "integrate_member2.py")
])

print("""
==============================================================
PIPELINE COMPLETED SUCCESSFULLY
==============================================================
""")
