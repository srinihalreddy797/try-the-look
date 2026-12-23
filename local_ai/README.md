# Local AI: try-on on your own graphics card

Runs the same model as the Hugging Face version (FASHN VTON v1.5) on this computer.
**No daily limit, no internet needed once installed, and photos never leave the computer.**

Needs: Windows, Python 3.11, git, an NVIDIA card (tested on an RTX 3050 laptop, 6 GB) and about 15 GB free disk.

## One-time setup
The model and its Python packages go in a `local-ai` folder **next to** the `trythelook` folder,
outside the repo because they are far too big for GitHub. (To put it elsewhere, set `LOCAL_AI_HOME`.)

Run from the folder that contains `trythelook`:
```bash
mkdir local-ai
git clone https://github.com/fashn-AI/fashn-vton-1.5 local-ai/fashn-vton-1.5
python trythelook/local_ai/download.py          # 5.3 GB; safe to stop and run again
python -m venv local-ai/.venv
local-ai\.venv\Scripts\activate
pip install -r trythelook/local_ai/requirements.txt
pip install local-ai/wheels/torch-2.7.1+cu126-cp311-cp311-win_amd64.whl local-ai/wheels/torchvision-0.22.1+cu126-cp311-cp311-win_amd64.whl
pip install --no-deps fashn-human-parser==0.1.1
```
`--no-deps` stops pip from adding a second copy of PyTorch or OpenCV.
The `local-ai/wheels` folder can be deleted after installing.

## Use it
1. In `backend/.env` set `TRYON_PROVIDER=local`.
2. Double-click `local_ai/start.bat` and wait for **Ready on NVIDIA…**. Keep the window open.
3. Start the backend and frontend as usual.

`LOCAL_AI_STEPS` (default 30) trades quality for speed: 20 takes about two thirds of the time.

## How it works
`server.py` loads the model once and keeps it on the graphics card. The backend's `LocalProvider`
sends it the two photos and gets the finished picture back. It is a separate program so that the
website's backend stays small and quick to restart. It only accepts connections from this computer
and handles one try-on at a time, because the card has memory for only one.
