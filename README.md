# Ant Forest Auto Collector

Automatically collect energy from friends' Ant Forest (蚂蚁森林) via iPhone Mirroring on macOS.

## How it works

1. Uses macOS **iPhone Mirroring** to display iPhone screen on Mac
2. First round: detects buttons by **HSV color matching** (OpenCV) and locks coordinates
3. Subsequent rounds: **blind-clicks** locked coordinates at full speed
4. Stops when max rounds reached or user presses Ctrl+C

## Requirements

- macOS Sequoia 15+ (iPhone Mirroring)
- iPhone logged into same Apple ID
- Python 3.10+
- [cliclick](https://github.com/BlueM/cliclick) (`brew install cliclick`)
- opencv-python-headless, numpy

## Setup

```bash
brew install cliclick
python3 -m venv venv
./venv/bin/pip install opencv-python-headless numpy
```

## Usage

1. Open iPhone Mirroring, navigate to a friend's Ant Forest page
2. Run:

```bash
./venv/bin/python3 antforest.py      # default 50 rounds
./venv/bin/python3 antforest.py 30   # 30 rounds
```

3. Press Ctrl+C to stop anytime

## How detection works

- **"一键收" (Collect All)**: Yellow button, HSV range [20-35, 100-255, 200-255], horizontally centered
- **"找能量" (Find Energy)**: Orange button, HSV range [10-22, 120-255, 200-255], right edge

Constraints to filter false positives:
- Shape: aspect ratio 1.8 ~ 4.0, area 3000 ~ 25000 pixels
- Position: "Collect" must be above and to the left of "Find" (x < 65% of Find's x)
- If "Collect" not detected in round 1, its position is estimated from "Find" position
