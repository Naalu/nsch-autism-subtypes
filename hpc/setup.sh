#!/bin/bash
# Set up the Python environment once, on a cluster login node, from the repo root.
# The compute nodes share this folder, so jobs run .venv/bin/python directly
# and never install anything themselves.
set -euo pipefail

if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"
# Keep uv's package cache out of the small home quota.
export UV_CACHE_DIR="${UV_CACHE_DIR:-/scratch/$USER/.uv-cache}"

uv sync --frozen
.venv/bin/python -c "import nsch_subtypes, numpy, pandas; print('environment ready: numpy', numpy.__version__)"

mkdir -p logs/slurm results_k4
for f in lca_k4.npz replicate.json forward_2025.json age_bands.json crosscheck_kmeans.json; do
    [ -f "results_k4/$f" ] || echo "still needed from your computer: results_k4/$f"
done
