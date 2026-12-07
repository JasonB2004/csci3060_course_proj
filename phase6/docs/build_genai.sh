#!/usr/bin/env bash
# Re-exports the Phase 6 Claude session to genai_disclosure_phase6.md and builds the PDF.
# Run right before submitting so the log is complete.
set -euo pipefail
cd "$(dirname "$0")"
python3 export_genai_log.py
pandoc genai_disclosure_phase6.md -s --no-highlight -H report_style.html \
    --metadata pagetitle="Phase 6 GenAI Disclosure" -o genai_disclosure_phase6.html
weasyprint genai_disclosure_phase6.html genai_disclosure_phase6.pdf 2>/dev/null
rm -f genai_disclosure_phase6.html
cp genai_disclosure_phase6.pdf ../../canvas_submission/genai_disclosure_phase6.pdf
echo "Built genai_disclosure_phase6.pdf and copied it to canvas_submission/"
