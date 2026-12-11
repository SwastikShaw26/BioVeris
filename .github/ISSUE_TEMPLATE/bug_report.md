---
name: Bug Report
description: File a bug report to help us improve BioVeris
title: "[Bug] "
labels: ["bug"]
body:
  - type: textarea
    id: description
    attributes:
      label: Description
      description: A clear and concise description of what the bug is.
      placeholder: e.g. Simulation results don't match expected values...
    validations:
      required: true

  - type: textarea
    id: reproduction
    attributes:
      label: Reproduction Steps
      description: Steps to reproduce the behavior
      placeholder: |
        1. Load model...
        2. Set parameters...
        3. Run simulation...
        4. Observe incorrect result...
    validations:
      required: true

  - type: select
    id: severity
    attributes:
      label: Severity
      description: How severe is this bug?
      options:
        - minor
        - major
        - critical
      default: major
    validations:
      required: true

  - type: input
    id: model
    attributes:
      label: Model Information
      description: SBML model file or identifier (if applicable)
      placeholder: e.g. michaelis-menten.xml
    validations:
      required: false

  - type: input
    id: environment
    attributes:
      label: Environment
      description: OS, Python version, etc.
      placeholder: e.g. Ubuntu 22.04, Python 3.11
    validations:
      required: false
---

Please fill in the sections above to help us diagnose and fix the issue.