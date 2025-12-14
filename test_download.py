#!/usr/bin/env python3
"""
Test script to run openneuro download without package installation.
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

