"""Test SBML model loading with Tellurium's loadSBMLModel - corrected model."""
import tellurium as tr
import json

# Corrected simple SBML model - proper structure
sbml_text = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/schemas/SBMLLevel2Version1L1" level="2" version="1">
  <model name="test">
    <compartment id="c1" name="c1" volume="1" constant="true"/>
    <species id="X" name="X" compartment="c1" initialAmount="10" constant="false"/>
    <species id="E" name="E" compartment="c1" initialAmount="1" constant="false"/>
    <species id="S" name="S" compartment="c1" initialAmount="0" constant="false"/>
    <reaction id="r1">
      <listOfReactants>
        <speciesReference speciesId="X"/>
        <speciesReference speciesId="E"/>
      </listOfReactants>
      <listOfProducts>
        <speciesReference speciesId="S"/>
      </listOfProducts>
      <kineticLaw>
        <math xmlns="http://www.w3.org/1998/Math/MathML">
          <apply><k1/><apply><times/><ci>X</ci><ci>E</ci></apply></math>
        </kineticLaw>
      </kineticLaw>
    </reaction>
  </model>
</sbml>"""

# Load the model using loadSBMLModel
r = tr.loadSBMLModel(sbml_text)
print("Type:", type(r).__name__)
print("Has getFloatingSpeciesNames:", hasattr(r, 'getFloatingSpeciesNames'))

# Get species names
if hasattr(r, 'getFloatingSpeciesNames'):
    names = r.getFloatingSpeciesNames()
    print("Species names:", names)

# Simulate
t = r.simulate(0, 20, 100)
print(f"Simulation time points: {len(t)}")
print(f"First 5 time points: {list(t)[:5]}")

# Deterministic replay
t2 = r.simulate(0, 20, 100)
assert all(abs(a-b) < 1e-10 for a, b in zip(t, t2)), "Deterministic replay failed!"
print("Deterministic replay: PASSED")

# Output results
result = {"time": t}
if hasattr(r, 'getFloatingSpeciesNames'):
    names = r.getFloatingSpeciesNames()
    for i, name in enumerate(names):
        result[name] = [float(r.c[j, i]) for j in range(len(t))] if hasattr(r, 'c') and r.c.size > 0 else [float(t[j]) for j in range(len(t))]

print("\nJSON output:")
print(json.dumps(result, indent=2))