#!/usr/bin/env bash
# Builds "Phase 6 Integration Report" .pdf and .docx from phase6_report.md.
# Needs pandoc and weasyprint. The PDF uses Tinos (metric-compatible with Times New Roman)
# from Google Fonts; the DOCX takes its styles from the Phase 5 report (Times New Roman 12).
set -euo pipefail
cd "$(dirname "$0")"
pandoc phase6_report.md -f markdown-smart -s --no-highlight -H report_style.html --metadata pagetitle="Phase 6 Integration Report" -o phase6_report.html
weasyprint phase6_report.html "Phase 6 Integration Report.pdf"
pandoc phase6_report.md -f markdown-smart --no-highlight --reference-doc="../../phase5/docs/Phase 5 Test Report.docx" -o "Phase 6 Integration Report.docx"
rm -f phase6_report.html
echo "Built: Phase 6 Integration Report.pdf / .docx"
