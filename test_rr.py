"""Test RoadRunner simulation with Tellurium."""
import tellurium as tr
import json

# Simple SBML model
sbml_text = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/schemas/SBMLLevel2Version1L1" level="2" version="1">
  <model name="test">
    <compartment id="c1" name="c1" volume="1" constant="true"/>
    <species id="X" name="X" compartment="c1" initialAmount="10" constant="false"/>
    <species id="E" name="E" compartment="c1" initialAmount="1" constant="false"/>
    <species id="S" name="S" compartment="c1" initialAmount="0" constant="false"/>
    <reaction id="r1">
      <reactants>
        <species speciesId="X"/>
        <species speciesId="E"/>
      </reactants>
      <products>
        <species speciesId="S"/>
      </products>
      <kineticLaw>
        <math xmlns="http://www.w3.org/1998/Math/MathML">
          <apply><k1/><apply><times/><ci>X</ci><ci>E</ci></apply></math>
        </kineticLaw>
    </reaction>
  </model>
</sbml>"""

# Load the model - tellurium loada accepts Antimony, which this SBML should work with
r = tr.loada(sbml_text)
print("Type:", type(r))
print("State variables:", r.getStateVariables() if hasattr(r, 'getStateVariables') else "N/A")

# Simulate
t = r.simulate(0, 20, 100)
print(f"Simulation time points: {len(t)}")
print(f"First 5 time points: {t[:5]}")

# Check concentrations
if hasattr(r, 'c'):
    print("Concentrations shape:", r.c.shape)
    print("First 5 concentrations:", r.c[:5].tolist() if hasattr(r.c[:5], 'tolist') else list(r.c[:5]))
elif hasattr(r, 'X'):
    print("X:", r.X[:5] if len(r.X) > 5 else r.X)

# Deterministic replay
t2 = r.simulate(0, 20, 100)
assert all(abs(a-b) < 1e-10 for a, b in zip(t, t2)), "Deterministic replay failed!"
print("Deterministic replay: PASSED")

# Output results
result = {"time": t, "concentrations": {}}
# Try to get species names
if hasattr(r, 'getFloatingSpeciesNames'):
    names = r.getFloatingSpeciesNames()
    print("Species names:", names)
    for i, name in enumerate(names):
        if hasattr(r, 'c') and i < r.c.shape[1]:
            result["concentrations"][name] = r.c[:, i].tolist()
        elif hasattr(r, 'X') and i < len(r.X):
            result["concentrations"][name] = r.X[i:].tolist() if i < len(r.X) else r.X

print("\nJSON output:")
print(json.dumps(result, indent=2))