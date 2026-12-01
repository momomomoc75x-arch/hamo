#!/data/data/com.termux/files/usr/bin/bash

echo "======================================"
echo "       HAMO AI - PROJECT REPORT"
echo "======================================"

echo
echo "[1] Latest commits"
git log -5 --oneline

echo
echo "[2] Architecture change"
git show aa46040 -- buildozer.spec

echo
echo "[3] Current build configuration"
grep -E '^(title|package.name|package.domain|requirements|android.api|android.minapi|android.archs)' buildozer.spec

echo
echo "[4] GitHub Actions workflow"
if [ -f .github/workflows/build.yml ]; then
    cat .github/workflows/build.yml
else
    echo "Workflow file not found"
fi

echo
echo "[5] Project status"
git status --short

echo
echo "======================================"
echo "          REPORT FINISHED"
echo "======================================"
