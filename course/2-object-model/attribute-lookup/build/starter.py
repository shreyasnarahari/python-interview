"""Do by hand what Python does for obj.name."""


def lookup(obj: object, name: str) -> object:
    """Return what obj.name would return, or raise AttributeError as it would.

    Reproduce the default rules for an instance that has a __dict__:
    - classes of the hierarchy in the order of the MRO;
    - data descriptors, the instance dictionary, other descriptors and plain class attributes,
      in the right order. A descriptor may have any combination of __get__, __set__ and
      __delete__;
    - __getattr__ of the class, if everything else has failed.

    Use only type(), __mro__ and __dict__ to find things. Do not let Python do the lookup for
    you: no getattr, hasattr, inspect, operator, eval or __getattribute__.

    You may ignore objects without a __dict__, classes with their own __getattribute__, and
    descriptors whose __get__ raises AttributeError.
    """
    raise NotImplementedError
