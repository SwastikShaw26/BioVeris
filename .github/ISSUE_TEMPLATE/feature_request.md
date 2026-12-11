---
name: Feature Request
description: Request a new feature or improvement
title: "[Feature] "
labels: ["enhancement"]
body:
  - type: textarea
    id: description
    attributes:
      label: Description
      description: A clear and concise description of the requested feature.
      placeholder: e.g. Add parameter control for reaction rate...
    validations:
      required: true

  - type: select
    id: priority
    attributes:
      label: Priority
      description: How important is this feature?
      options:
        - low
        - medium
        - high
      default: medium
    validations:
      required: true

  - type: textarea
    id: use_case
    attributes:
      label: Use Case
      description: Explain why this feature is needed and the biological context.
      placeholder: |
        e.g. I need to model enzyme kinetics for my research on...
    validations:
      required: false

  - type: input
    id: model
    attributes:
      label: Related Model
      description: SBML model or identifier if relevant.
      placeholder: e.g. lotka-volterra.xml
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

Describe the feature you'd like to see in BioVeris. Be as specific as possible about the biological use case and expected outcome.