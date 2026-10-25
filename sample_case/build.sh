#!/bin/sh
# Builds the fictional sample case and runs both programs on it.
# The case is built in passes because the invoices price each paper by its word count,
# and the fee request in the case quotes and attaches the invoices.
set -e
cd "$(dirname "$0")"
mkdir -p out
python3 -W ignore invoices.py > /dev/null
for pass in 1 2 3; do
  rm -rf out/documents
  python3 -W ignore render.py > /dev/null
  python3 export_case.py > /dev/null
  python3 -W ignore ../wordworth/engine.py out > out/engine_log.txt
  python3 -W ignore invoices.py > /dev/null
  python3 patch_numbers.py > /dev/null
done
rm -rf out/documents
python3 -W ignore render.py
python3 export_case.py
python3 -W ignore ../wordworth/engine.py out > out/engine_log.txt
python3 -W ignore invoices.py
python3 export_case.py
rm -rf out/reports
python3 -W ignore ../wordworth/wordworth.py out
python3 -W ignore ../padlock/padlock.py out
python3 -W ignore readme.py
