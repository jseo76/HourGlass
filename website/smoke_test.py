"""Smoke test for all critical HourGlass paths."""
import json, os, sys

# 1. License manager
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from license_manager import generate, validate, consume, remaining, admin_list
key = generate('smoketest@test.com', 2)
valid, info = validate(key)
assert valid, 'License validation failed'
assert info['remaining'] == 2
r = consume(key, 'case-001')
assert r == 1
assert remaining(key) == 1
print('PASS: License manager')

# 2. Court formats
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wordworth'))
import importlib.util
spec = importlib.util.spec_from_file_location('court_formats', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wordworth', 'court_formats.py'))
cf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cf)
PRESETS = cf.PRESETS
dropdown_options = cf.dropdown_options
assert len(PRESETS) >= 49
opts = dropdown_options()
assert len(opts) == 4
print(f'PASS: Court formats ({len(PRESETS)} presets, {len(opts)} groups)')

# 3. Engine
import pymupdf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'wordworth'))
import engine
words_of = engine.words_of
classify = engine.classify
TOK = engine.TOK
sample = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sample_case', 'out', 'documents', '2025-01-06 H01 Which court is best for dads.pdf')
doc = pymupdf.open(sample)
ws = words_of(doc[0])
assert len(ws) > 10
result = classify({'kind': 'email', 'date': '2025-01-06', 'title': 'Test'}, doc)
assert len(result) > 0
doc.close()
print(f'PASS: Engine ({len(ws)} words, {len(result)} classified)')

# 4. App module loads
import app
assert app.app is not None
print('PASS: App module')

# 5. Required files
files = ['index.html', 'scanner.js', 'app.py', 'requirements.txt', 'license_manager.py', 'login.html', 'animation.html']
missing = [f for f in files if not os.path.exists(f)]
assert not missing, f'Missing: {missing}'
print(f'PASS: All {len(files)} required files present')

print()
print('=== ALL SMOKE TESTS PASSED ===')
