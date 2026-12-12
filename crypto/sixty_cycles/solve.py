# Sixty Cycles solver: rebuild the 64 zero-cross samples from NESO GB 1-s frequency data,
# search boundary-ambiguous samples, confirm with the vault's own HMAC, decrypt.
# Usage: uv run --with numpy python solve.py   (needs data/fnew-2026-11.csv from NESO)
import runpy, sys
sys.argv = ['search.py', '0.08']
runpy.run_path('scripts/search.py', run_name='__main__')
