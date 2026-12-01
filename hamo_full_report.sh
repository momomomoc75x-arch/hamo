#!/data/data/com.termux/files/usr/bin/bash

REPORT="HAMO_FULL_REPORT.txt"

{
echo "================================================"
echo "             HAMO FULL PROJECT REPORT"
echo "================================================"
echo "Date: $(date)"
echo

echo "========== 1. LATEST COMMITS =========="
git log -8 --oneline
echo

echo "========== 2. PROJECT STATUS =========="
git status --short
echo

echo "========== 3. CHANGE SUMMARY =========="
git diff --stat
echo

echo "========== 4. ALL TRACKED CHANGES =========="
git diff
echo

echo "========== 5. NEW FILES =========="
git ls-files --others --exclude-standard
echo

echo "========== 6. BUILD CONFIGURATION =========="
cat buildozer.spec
echo

echo "========== 7. GITHUB WORKFLOW =========="
if [ -f .github/workflows/build.yml ]; then
    cat .github/workflows/build.yml
else
    echo "Workflow not found"
fi
echo

echo "========== 8. MAIN.PY FILE INFO =========="
if [ -f main.py ]; then
    wc -l main.py
    ls -lh main.py
fi
echo

echo "========== 9. REMOTE REPOSITORY =========="
git remote -v
echo

echo "========== 10. LATEST APK BUILDS =========="
gh run list --limit 5
echo

echo "================================================"
echo "                 REPORT COMPLETE"
echo "================================================"

} > "$REPORT" 2>&1

echo "Report saved: $REPORT"
echo "Open it with:"
echo "cat $REPORT"
