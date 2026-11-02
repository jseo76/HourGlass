import os
import tempfile

# every test session gets its own empty data folder (templates still come from data/templates)
os.environ.setdefault("OFFICE_DATA", tempfile.mkdtemp())
