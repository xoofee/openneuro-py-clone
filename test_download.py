#!/usr/bin/env python3
"""
Test script to run openneuro download without package installation.

10MB/s downloaded in 5 min

Import successful, running download...

👋 Hello! This is openneuro-py 0.0.0. Great to see you! 🤗

   👉 Please report problems 🤯 and bugs 🪲 at
      https://github.com/hoechenberger/openneuro-py/issues

🌍 Preparing to download ds004346 …
📁 Traversing directories for ds004346 : 19 entities [00:05,  3.30 entities/s]
📥 Retrieving up to 19 files (5 concurrent downloads).
✅ Finished downloading ds004346.

🧠 Please enjoy your brains.


"""

import sys
import os
from pathlib import Path

# Add the src directory to Python path
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

print(f"Added {src_dir} to Python path")

# Now import and run
import openneuro

print("Import successful, running download...")

# Run the download command
openneuro.download(
    dataset='ds004346',
    target_dir='D:/work/bio/mcg_meg/flux/OpenNeuroDatasets/dataset/ds004346',
    include=['sub-01/**/*']
)

