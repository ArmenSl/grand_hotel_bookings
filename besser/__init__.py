"""Minimal local stand-in for the `besser` package.

The workspace ships `buml/domain_model.py`, which imports
`besser.BUML.metamodel.structural`. The full BESSER library is not a runtime
dependency of the generated application, so a lightweight local implementation
of the handful of metamodel elements used by the domain model is provided here.
It keeps the B-UML source importable without installing the heavy tooling.
"""
