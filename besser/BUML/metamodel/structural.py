"""Minimal structural metamodel used by `buml/domain_model.py`.

Implements, as plain value objects, exactly the metamodel elements the B-UML
source of this project constructs: classes, properties, binary associations,
enumerations and primitive types. Attribute ORDER in the source files must not
depend on anything beyond keyword arguments, so every element accepts the
arguments it is given and stores them as plain attributes.
"""

from typing import Any


class _PrimitiveType:
    """Singleton-style primitive datatype (String, Integer, Float, ...)."""

    def __init__(self, name: str):
        self.name = name

    def __repr__(self) -> str:
        return self.name

    def __eq__(self, other):
        return isinstance(other, _PrimitiveType) and other.name == self.name

    def __hash__(self):
        return hash(("primitive", self.name))


StringType = _PrimitiveType("String")
IntegerType = _PrimitiveType("Integer")
FloatType = _PrimitiveType("Float")
BooleanType = _PrimitiveType("Boolean")
TimeType = _PrimitiveType("Time")
DateType = _PrimitiveType("Date")
DateTimeType = _PrimitiveType("DateTime")
TimeDeltaType = _PrimitiveType("TimeDelta")
AnyType = _PrimitiveType("Any")


class _Element:
    """Base class for every named metamodel element."""

    def __init__(self, name=None, **kwargs: Any):
        self.name = name
        for key, value in kwargs.items():
            setattr(self, key, value)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(name={self.name!r})"


class Multiplicity(_Element):
    def __init__(self, lower, upper, **kwargs):
        super().__init__(lower=lower, upper=upper, **kwargs)


class EnumerationLiteral(_Element):
    pass


class Enumeration(_Element):
    def __init__(self, name=None, **kwargs):
        super().__init__(name=name, **kwargs)
        self.literals = getattr(self, "literals", None) or set()


class Class(_Element):
    def __init__(self, name=None, **kwargs):
        super().__init__(name=name, **kwargs)
        self.attributes: set = set()


class Property(_Element):
    pass


class Method(_Element):
    pass


class Parameter(_Element):
    pass


class BinaryAssociation(_Element):
    pass


class Generalization(_Element):
    pass


class AssociationClass(_Element):
    pass


class Constraint(_Element):
    pass


class Metadata(_Element):
    pass


class MethodImplementationType(_Element):
    pass


class DomainModel(_Element):
    def __init__(self, name=None, types=None, associations=None,
                 generalizations=None, metadata=None, **kwargs):
        super().__init__(
            name=name,
            types=types or set(),
            associations=associations or set(),
            generalizations=generalizations or set(),
            metadata=metadata,
            **kwargs,
        )
