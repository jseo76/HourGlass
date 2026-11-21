#!/usr/bin/env bash
# Install Cline as the autonomous coding brain in an office VM.
#
#   bash install-cline.sh product    # Office #1: extensions, add-ons, websites, Etsy
#   bash install-cline.sh skincare   # Office #2: skincare sales & distribution
#   bash install-cline.sh legal      # Office #3: sell PadLock to firms, non-profits
#
# Idempotent: safe to re-run. Needs Node 20+ and (for the office engine) Python 3.10+.
set -euo pipefail

PROFILE="${1:-product}"
case "$PROFILE" in
  product|skincare|legal) ;;
  *) echo "usage: $0 [product|skincare|legal]" >&2; exit 2 ;;
esac

echo "==> Installing Cline for the '$PROFILE' office"

# 1) Node 20+
if ! command -v node >/dev/null 2>&1; then
  echo "Node.js is required (20+, 22 recommended). Install it, then re-run." >&2
  exit 1
fi
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
if [ "$NODE_MAJOR" -lt 20 ]; then
  echo "Node $NODE_MAJOR is too old; Cline needs 20+." >&2
  exit 1
fi

# 2) Cline CLI (idempotent)
if command -v cline >/dev/null 2>&1; then
  echo "==> Cline already installed: $(cline --version)"
else
  echo "==> Installing Cline CLI"
  npm install -g cline
fi

# 3) Per-office toolchain
echo "==> Installing the '$PROFILE' toolchain"
case "$PROFILE" in
  product)
    # Chrome extensions, Workspace add-ons, websites, Etsy
    npm install -g @google/clasp http-server 2>/dev/null || true
    npx --yes playwright install chromium 2>/dev/null || true
    ;;
  skincare)
    # Sales & distribution: imaging + spreadsheet/CRM glue
    python3 -m pip install --quiet pillow openpyxl requests 2>/dev/null || \
      pip install --quiet pillow openpyxl requests 2>/dev/null || true
    npm install -g sharp-cli 2>/dev/null || true
    ;;
  legal)
    # Research + outreach for law firms / non-profits
    python3 -m pip install --quiet requests pypdf python-docx 2>/dev/null || \
      pip install --quiet requests pypdf python-docx 2>/dev/null || true
    npx --yes playwright install chromium 2>/dev/null || true
    ;;
esac

# 4) Foundry bridge: point Cline at the open24-7 models
#    Cline reads these as run flags too (CLINE_* in .env, see the plugin).
if [ -n "${FOUNDRY_ENDPOINT:-}" ] && [ -n "${FOUNDRY_API_KEY:-}" ]; then
  echo "==> Linking Cline to Azure Foundry"
  cline auth -p openai-compatible \
    -b "$FOUNDRY_ENDPOINT" \
    -k "$FOUNDRY_API_KEY" \
    -m "${CLINE_MODEL:-${OFFICE_MODEL:-gpt-4.1}}" \
    ${FOUNDRY_API_VERSION:+--azure-api-version "$FOUNDRY_API_VERSION"}
else
  echo "==> FOUNDRY_ENDPOINT / FOUNDRY_API_KEY not set; Cline will use the FOUNDRY_* values from .env at run time."
fi

# 5) Enable the office plugin
if [ -f "run.py" ]; then
  python3 run.py plugin-enable cline 2>/dev/null || python run.py plugin-enable cline || true
else
  echo "==> Run 'python run.py plugin-enable cline' from the python/ directory."
fi

echo "==> Done. Verify with: cline --version && cline config"