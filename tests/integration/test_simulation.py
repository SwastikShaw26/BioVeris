"""Test script for the BioVeris simulation engine."""
import tellurium as tr
import json

# Load Michaelis-Menten model using loada
r = tr.loada("""
$X + $E <-> $C -> $P + $E
$X = 10, $E = 1, $C = 0, $P = 0
k1 = 0.1, k2 = 0.01, k3 = 0.5
""")

print("Species names:", r.getSpeciesNames())
print("Parameter names:", r.getParameterNames())

# Run simulation
t, X, E, C, P = r.simulate(0, 20, 100)

print(f"\nSimulation: {len(t)} time points")
print(f"Time range: {t[0]:.2f} - {t[-1]:.2f}")
print(f"X (substrate) final: {X[-1]:.4f}")
print(f"P (product) final: {P[-1]:.4f}")

# Deterministic replay test
t2, X2, E2, C2, P2 = r.simulate(0, 20, 100)
assert all(a == b for a, b in zip(X, X2)), "Deterministic replay failed!"
print("\nDeterministic replay: PASSED")

# Output results as JSON
result = {
    "time": t,
    "X": X,
    "E": E,
    "C": C,
    "P": P
}
print("\nJSON output:")
print(json.dumps(result, indent=2))