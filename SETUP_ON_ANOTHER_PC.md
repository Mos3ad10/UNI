# Set up the complete project on another Windows PC

This guide is for a person or AI coding agent working on a **different PC**.
Follow the steps in order. Report what actually passed; do not claim the app
works until the local test screen opens and answers a request.

## What is on GitHub

- The [Code repository](https://github.com/Mos3ad10/UNI) has source code,
  configuration, tests, reports, and the download and verification scripts.
  A Git clone alone is **not runnable** because large runtime files are excluded
  from Git.
- The [complete local bundle Release](https://github.com/Mos3ad10/UNI/releases/tag/full-local-bundle-2026-11-29)
  has 14 attached files: one core archive, 12 Qwen model parts, and
  `SHA256SUMS.txt`. The core archive contains the final processed catalog,
  rating-history files, selected LightGBM ranker, and active app code. The
  download script verifies the 14 files and restores the five model shards.
- The [standalone final dataset Release](https://github.com/Mos3ad10/UNI/releases/tag/final-dataset-2026-11-30)
  contains the final processed serving data for anyone who needs the data
  separately. It is already included in the complete local bundle; do **not**
  download it again when setting up the app.
- Original raw MovieLens and IMDb source downloads, old models, and the
  owner's `.env` token are **not** included. Each user supplies their own TMDb
  token if they want posters or verified actor/company lookup.

## 1. Check the new PC before downloading

Use Windows PowerShell in VS Code or an Anaconda PowerShell Prompt. Confirm that the PC
has a supported NVIDIA CUDA GPU, a working driver, and at least **35 GB free**
for the Release download and restored project, plus space for the Python
environment. The original working PC used an RTX 4070 and Python 3.10.19;
another PC has not been validated. Run:

```powershell
nvidia-smi
git --version
conda --version
Get-PSDrive -Name C
```

Install [Git for Windows](https://git-scm.com/download/win) and
[Miniconda](https://www.anaconda.com/docs/getting-started/miniconda/install)
if they are missing. If `conda` is unavailable only inside VS Code, open an
Anaconda PowerShell Prompt. If the GPU or driver cannot run CUDA, stop and report that
blocker. Do not replace Qwen with Ollama or a cloud model.

## 2. Clone the source code

Choose a location with enough disk space. This example uses Documents:

```powershell
$repoRoot = Join-Path $env:USERPROFILE 'Documents\UNI'
git clone https://github.com/Mos3ad10/UNI.git $repoRoot
Set-Location -LiteralPath $repoRoot
git status --short
```

If that folder already exists, **inspect it before changing it**. Confirm
`git remote -v` points to `Mos3ad10/UNI`, preserve local changes, and use
`git pull --ff-only` only when the working tree is clean. Do not delete an
existing project to make room.

## 3. Use the `subway_rl` Python environment

List the environments first:

```powershell
conda env list
```

If `subway_rl` already exists, use it and check that its Python version is
3.10.x:

```powershell
conda run -n subway_rl python --version
```

If it does **not** exist on this PC, create it once:

```powershell
conda create -n subway_rl python=3.10.19 pip -y
```

Do not create a second environment with another name. If an existing
`subway_rl` has an incompatible Python version or broken packages, report the
problem before changing or removing it.

## 4. Download and restore the complete bundle

From the cloned repository, run this command. The script uses only Python's
standard library. It reads the pinned public Release, downloads all 14 files,
checks their SHA-256 digests, and restores the complete project:

```powershell
Set-Location -LiteralPath $repoRoot
$bundleRoot = Join-Path $env:USERPROFILE 'Downloads\MovieRecommender_GitHub_Bundle'
conda run -n subway_rl python -m scripts.download_full_release --destination $bundleRoot
```

The download is about **16.6 GB** and may take time. A repeated command skips
verified completed assets and resumes partial downloads. It never treats an
incomplete asset as complete. The success message must say `Complete local
project:` followed by the restored folder path. The restored folder is:

```text
<bundleRoot>\MovieRecommender_Friend
```

If the automatic download is blocked by the network, download the 14 attached
files manually from the complete bundle Release into one folder, then run:

```powershell
conda run -n subway_rl python -m scripts.assemble_release $bundleRoot
```

Do not download GitHub's automatic “Source code (zip)” and mistake it for the
complete bundle. Do not rename numbered model parts. On a failed extraction,
inspect the error and any partial `MovieRecommender_Friend` folder before
retrying; the restore script will not overwrite it.

## 5. Install and check the runtime

Open the **restored** project folder, not the source-only clone:

```powershell
$appRoot = Join-Path $bundleRoot 'MovieRecommender_Friend'
Set-Location -LiteralPath $appRoot
conda run -n subway_rl python -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu118
conda run -n subway_rl python -m pip install .
conda run -n subway_rl python -c "import torch; print(torch.cuda.is_available())"
```

The last command must print `True`. If it prints `False`, stop and report the
GPU, driver, and PyTorch/CUDA result. Use the
[official PyTorch installation guidance](https://pytorch.org/get-started/locally/)
to investigate compatibility; do not silently change the pinned model or use
a cloud substitute. The app checks the serving data, ranker, and model hashes
when it loads them.

## 6. Optional TMDb token

General movie chat runs without a token. Posters and verified actor/company
requests need the new user's own
[TMDb API Read Access Token](https://www.themoviedb.org/settings/api). If the
user wants those features, create `MovieRecommender_Friend\.env` locally with:

```text
TMDB_READ_ACCESS_TOKEN=the_new_users_token
```

Never commit, upload, or print the actual token. The `.env` file is ignored by
Git. If no token is available, explain that those TMDb-backed features are
unavailable; do not claim they were tested.

## 7. Start and test the app

From `$appRoot`:

```powershell
conda run -n subway_rl python -m scripts.start_test_ui --no-open
```

Open <http://127.0.0.1:8501> in the PC's browser. Try a simple request such
as “Give me the top five films in 2024.” The first request may take longer
while the local Qwen model loads. If the app fails, inspect
`.cache\ui_preview\api.txt`, `ui.txt`, and `posters.txt` inside `$appRoot`.
The launcher uses local ports 8000 and 8501; the poster helper uses its
configured local port when a TMDb token is present.

For an extra code check after installation, install the pinned test tools and
run the project suite:

```powershell
conda run -n subway_rl python -m pip install pytest==9.1.1 httpx==0.28.1
conda run -n subway_rl python -m pytest -q
```

Report the actual result on this PC. Do not reuse the original PC's test
result as proof of this installation.

## Agent handoff

When finished, tell the user the restored folder path, GPU and CUDA result,
whether all Release assets verified, whether the app answered a request, and
any missing TMDb-only features or blockers. Keep all model inference local.
Do not retrain models, alter the dataset, or delete existing files as part of
the transfer.
