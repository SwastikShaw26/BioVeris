"""Check RoadRunner parameter access."""
import tellurium as tr

# Minimal SBML string
mm_sbml = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/schemas/SBMLLevel2Version1L1" level="2" version="1">
  <model name="mm kinetics">
    <compartment id="c1" name="c1" volume="1" constant="true"/>
    <species id="S" name="substrate" compartment="c1" initialAmount="10" constant="false"/>
    <species id="E" name="enzyme" compartment="c1" initialAmount="1" constant="false"/>
    <species id="P" name="product" compartment="c1" initialAmount="0" constant="false"/>
    <reaction id="r1">
      <listOfReactants>
        <speciesReference speciesId="S"/>
        <speciesReference speciesId="E"/>
      </listOfReactants>
      <listOfProducts>
        <speciesReference speciesId="P"/>
      </listOfProducts>
      <kineticLaw>
        <math xmlns="http://www.w3.org/1998/Math/MathML">
          <apply><k1/><apply><times/><ci>S</ci><ci>E</ci></apply></math>
        </kineticLaw>
      </kineticLaw>
    </reaction>
  </model>
</sbml>"""

rm = tr.loadSBMLModel(mm_sbml)
print("Type:", type(rm).__name__)
print("Has k1 attr:", hasattr(rm, 'k1'))
print("getParameterNames:", rm.getParameterNames() if hasattr(rm, 'getParameterNames') else 'N/A')
print("k1 via getParameter:", rm.getParameter('k1') if hasattr(rm, 'getParameter') else 'N/A')
print("c shape:", rm.c.shape if hasattr(rm, 'c') and rm.c.size > 0 else 'N/A')
print("c[:5]:", rm.c[:5].tolist() if hasattr(rm.c[:5], 'tolist') else list(rm.c[:5]) if hasattr(rm, 'c') else 'N/A')
# Try setting k1
try:
    rm.k1 = 0.5
    print("Set k1=0.5 successfully")
    print("New k1 value:", rm.k1)
except Exception as e:
    print(f"Error setting k1: {e}")
# Run simulation
t = rm.simulate(0, 20, 50)
print("Time points:", len(t))
print("c[:5]:", rm.c[:5].tolist() if hasattr(rm.c[:5], 'tolist') else list(rm.c[:5]) if hasattr(rm, 'c') else 'N/A')