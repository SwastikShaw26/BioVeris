"""Test SBML model loading with Tellurium."""
import tellurium as tr
import json

# Simple SBML model loaded via Tellurium's loadSBMLModel
sbml_text = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/schemas/SBMLLevel2Version1L1" level="2" version="1">
  <model name="test" xmlns="urn:schemas-mitt-combine.org/v1" timeUnits="minute" concentrationUnits="mole/volume" lengthUnits="unknown" forCompartment="compartment_1">
    <compartment id="compartment_1" name="compartment_1" volume="1" constant="true"/>
    <species id="X" name="Substrate" compartment="compartment_1" initialAmount="10" constant="false"/>
    <species id="E" name="Enzyme" compartment="compartment_1" initialAmount="1" constant="false"/>
    <species id="S" name="Product" compartment="compartment_1" initialAmount="0" constant="false"/>
    <reaction id="r1" name="reaction1">
      <listOfReactants>
        <speciesReference speciesId="X" />
        <speciesReference speciesId="E" />
      </listOfReactants>
      <listOfProducts>
        <speciesReference speciesId="S" />
      </listOfProducts>
      <kineticLaw>
        <math xmlns="http://www.w3.org/1998/Math/MathML">
          <apply>
            <k1/>
            <apply>
              <times/>
              <ci>X</ci>
              <ci>E</ci>
            </apply>
          </apply>
        </math>
      </kineticLaw>
    </reaction>
  </model>
</sbml>"""

# Load the model
r = tr.loadSBMLModel(sbml_text)
print("Species names:", r.getSpeciesNames())
print("Parameter names:", r.getParameterNames())

# Run simulation
t, S = r.simulate(0, 20, 100)
print(f"Time points: {len(t)}")
print(f"Product S final concentration: {S[-1]:.4f}")

# Deterministic replay
t2, S2 = r.simulate(0, 20, 100)
assert all(abs(a-b) < 1e-10 for a, b in zip(S, S2)), "Deterministic replay failed!"
print("Deterministic replay: PASSED")

# Output results
result = {"time": t, "S": S}
print("\nJSON output:")
print(json.dumps(result, indent=2))