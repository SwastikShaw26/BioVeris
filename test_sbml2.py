"""Test SBML model loading with Tellurium's loadSBMLModel."""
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
    </reaction>
  </model>
</sbml>"""

# Load the model using loadSBMLModel
r = tr.loadSBMLModel(sbml_text)
print("Type:", type(r).__name__)
print("Has getFloatingSpeciesNames:", hasattr(r, 'getFloatingSpeciesNames'))
print("Has getConcentrations:", hasattr(r, 'getConcentrations'))

# Get species names
if hasattr(r, 'getFloatingSpeciesNames'):
    names = r.getFloatingSpeciesNames()
    print("Species names:", names)

# Simulate
t = r.simulate(0, 20, 100)
print(f"Simulation time points: {len(t)}")
print(f"First 5 time points: {list(t)[:5]}")

# Get concentrations
if hasattr(r, 'getConcentrations'):
    concs = r.getConcentrations()
    print("Concentrations shape:", concs.shape if hasattr(concs, 'shape') else "N/A")
    if hasattr(concs, '__getitem__'):
        print("First 5 conc values:", [concs[i] for i in range(min(5, len(concs)))])
elif hasattr(r, 'c'):
    print("c shape:", r.c.shape)
    print("First 5 c values:", r.c[:5].tolist() if hasattr(r.c[:5], 'tolist') else list(r.c[:5]))

# Deterministic replay
t2 = r.simulate(0, 20, 100)
assert all(abs(a-b) < 1e-10 for a, b in zip(t, t2)), "Deterministic replay failed!"
print("Deterministic replay: PASSED")

# Output results
result = {"time": t}
if hasattr(r, 'getFloatingSpeciesNames'):
    names = r.getFloatingSpeciesNames()
    for i, name in enumerate(names):
        if hasattr(r, 'getConcentrations'):
            vals = r.getConcentrations()
            result[name] = [vals[j] for j in range(len(t))]
        elif hasattr(r, 'c') and i < r.c.shape[1]:
            result[name] = r.c[:, i].tolist() if hasattr(r.c[:, i], 'tolist') else list(r.c[:, i])

print("\nJSON output:")
print(json.dumps(result, indent=2))