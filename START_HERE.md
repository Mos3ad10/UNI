# Open and run the clean movie recommender

If you are downloading from GitHub on another PC, start with
[SETUP_ON_ANOTHER_PC.md](SETUP_ON_ANOTHER_PC.md). A Git clone contains source
code only; that guide creates the `UNI` environment, gets the final data and
ranker from GitHub, and checks or downloads Qwen from Hugging Face. The
`subway_rl` commands below describe the original PC's existing environment.

## On your Windows PC

Copy this entire folder to any location. The friend needs a supported NVIDIA
GPU and driver to run the local Qwen3-8B model. The original PC used an RTX
4070 and Python 3.10.19; other GPUs have not been tested. Keep enough free
disk space for this folder plus the Python environment.

Install Miniconda. Open this folder in VS Code and run in its PowerShell
terminal, or use the Miniconda Prompt if `conda` is not recognized. Use the
existing `subway_rl` environment if it is already on this PC; run the first
command below only if it does not exist:

```powershell
conda create -n subway_rl python=3.10.19 pip -y
conda run -n subway_rl python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu118
conda run -n subway_rl python -m pip install .
conda run -n subway_rl python -c "import torch; print(torch.cuda.is_available())"
conda run -n subway_rl python -m scripts.start_test_ui --no-open
```

The CUDA check should print `True`. This setup reproduces the versions on the
original working PC but has not yet been tested on a second PC. For a different
GPU or driver, use the [official PyTorch CUDA choices](https://pytorch.org/get-started/previous-versions/).

For posters and verified actor/company searches, the friend must create their
own [TMDb API Read Access Token](https://www.themoviedb.org/settings/api).
Create a file named `.env` in this folder containing:

```text
TMDB_READ_ACCESS_TOKEN=their_own_token_here
```

Keep `.env` private. General movie chat works without it; the TMDb-backed
features require it. After starting the app, open <http://127.0.0.1:8501>.
Try “Give me the top three Pixar films from 2010 to 2020” or “I want the top
rated movies starring Tom Holland excluding the Spiderman movies.”

If startup fails, check `.cache/ui_preview/api.txt`, `ui.txt`, and
`posters.txt`. The app creates these cache files when it starts.
