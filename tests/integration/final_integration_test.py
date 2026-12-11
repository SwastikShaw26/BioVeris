"""Integration test for Batch 2 Tasks 3 and 4."""
import sys
sys.path.insert(0, '.')

from backend.models_registry import ModelInfo, LicenceStatus, _MODEL_REGISTRY, register, run_simulation
from backend.database import init_db, save_run, get_run, list_runs
import json

# Init database
init_db()

# Register model
mm = ModelInfo(
    model_id='mm_ktn',
    name='Michaelis-Menten Kinetics',
    description='Classic enzyme-catalysed reaction: S -> P catalysed by E.',
    version='1.0.0',
    source='SBML Level 2 Version 1 (Hucka et al., 2003)',
    licence=LicenceStatus.PUBLIC_DOMAIN,
    parameters={'k1': {'min': 0.001, 'max': 10.0, 'default': 0.1}},
)
register(mm)

print('=== Model Registry ===')
print(f'Registry size: {len(_MODEL_REGISTRY)}')
for mid, mi in _MODEL_REGISTRY.items():
    print(f'  {mid}: {mi.name} (licence: {mi.licence.value})')

print()
print('=== Simulation Tests ===')

# Baseline simulation
r = run_simulation()
print(f'Baseline: {len(r["time"])} time points')
print(f'  species: {list(r["species"].keys())}')
print(f'  S0 at t=0: {r["species"]["S0"][0]:.4f}')
print(f'  P at t=20: {r["species"]["P"][-1]:.4f}')

# Deterministic replay
r2 = run_simulation()
ok = all(abs(a-b) < 1e-10 for a, b in zip(r['species']['S0'], r2['species']['S0']))
print(f'Deterministic replay S0 matches: {ok}')

# Save to DB
saved = save_run(
    run_id='mm_ktn_baseline',
    model_id='mm_ktn',
    parameters={'k1': 0.1},
    outputs=r,
    execution_time=0.1
)
print(f'Saved to DB: {saved.run_id}')

# Retrieve from DB
got = get_run('mm_ktn_baseline')
print(f'Retrieved from DB: {got.run_id}')
if got:
    saved_data = json.loads(got.outputs)
    print(f'  Saved time points: {len(saved_data["time"])}')
    print(f'  Saved species S0: {len(saved_data["species"]["S0"])}')

# List runs
all_runs = list_runs()
print(f'Total runs in DB: {len(all_runs)}')
model_runs = list_runs(model_id='mm_ktn')
print(f'Runs for mm_ktn: {len(model_runs)}')

print()
print('=== Integration test COMPLETE ===')