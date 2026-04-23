import collections
from functools import reduce, wraps
from itertools import chain


# ── Simple sentinels and primitives ─────────────────────────────────────────

null = lambda *args, **kwargs: None


def closure(f):
    """Decorator: immediately calls the decorated callable with no arguments."""
    return f()


def inside(cls, name=None):
    """Decorator: sets the decorated object as an attribute of cls."""

    def put_inside(a):
        nonlocal name
        name = name if name is not None else a.__name__
        setattr(cls, name, a)
        return a

    return put_inside


def itemsetter(*items):
    if len(items) == 1:
        item = items[0]

        def g(obj, value):
            obj[item] = value
    else:

        def g(obj, values):
            for item, value in zip(items, values):
                obj[item] = value

    return g


class Singleton(type):
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class Stop(BaseException):
    """Raise to interrupt interactive notebook work."""

    pass


class Cache(dict):
    __slots__ = ('function',)

    def __init__(self, function):
        self.function = function

    def __getitem__(self, args):
        if not isinstance(args, tuple):
            args = (args,)
        if args not in self:
            super().__setitem__(args, self.function(*args))
        return super().__getitem__(args)

    def __setitem__(self, *args, **kwargs):
        raise TypeError("Cannot set value to Cache object")


def memoized(function):
    cache = Cache(function)

    @wraps(function)
    def _memoized(*args):
        return cache[args]

    _memoized.cache = cache
    return _memoized


def memo(function):
    cache = {}

    @wraps(function)
    def memoized_function(*args, **kwargs):
        entry = (args, tuple(sorted(kwargs.items())))
        if entry in cache:
            return cache[entry]
        result = function(*args, **kwargs)
        cache[entry] = result
        return result

    memoized_function.cache = cache
    return memoized_function


def compose(*args, l2r=True, r2l=False):
    funclist = list(args)
    if r2l:
        funclist.reverse()

    def composed_function(*args, **kwargs):
        res = funclist[0](*args, **kwargs)
        for f in funclist[1:]:
            res = f(res)
        return res

    return composed_function


def merged_dict(*dicts):
    ret = {}
    for d in dicts:
        ret.update(d)
    return ret


def dictmap(function, mapping):
    return {key: function(val) for key, val in type(mapping).items(mapping)}


def frozen_mapping(mapping):
    return tuple(sorted(mapping.items()))


def binom(n, k):
    k = min(k, n - k)
    return reduce(lambda a, b: a * (n - b) // (b + 1), range(k), 1)


def adder(left=None, right=None):
    if left is not None:
        return lambda x: left + x
    elif right is not None:
        return lambda x: x + right
    raise TypeError("operation only takes one of left or right")


def scaler(left=None, right=None):
    if left is not None:
        return lambda x: left * x
    elif right is not None:
        return lambda x: x * right
    raise TypeError("operation only takes one of left or right")


def power(exponent):
    return lambda x: x**exponent


# ── Counter / simple data structures ────────────────────────────────────────


class Ticker:
    def __init__(self, value=0):
        self.count = value

    def increment(self):
        self.count += 1

    def reset(self, value=0):
        self.count = value

    def read(self):
        return self.count

    def __repr__(self):
        return f'Ticker({self.count})'


class DSU:
    """Disjoint Set Union (Python-level, not numba)."""

    def __init__(self):
        self.rank = 0
        self.parent = self

    def find(self):
        if self.parent is self:
            return self
        root = self.parent.find()
        self.parent = root
        return root

    def union(x, y):
        x = x.find()
        y = y.find()
        if x is y:
            return False
        if x.rank < y.rank:
            x, y = y, x
        y.parent = x
        if x.rank == y.rank:
            x.rank += 1
        return True


# ── Attribute / Namespace ────────────────────────────────────────────────────


class _Flag:
    pass


_flag = _Flag()


class Attribute(str):
    """Interned string used as a dict key with attribute-access semantics."""

    _aa_insts = {}

    def __new__(cls, name):
        try:
            return cls._aa_insts[cls, name]
        except KeyError:
            inst = super().__new__(cls, name)
            cls._aa_insts[cls, name] = inst
            return inst

    def __repr__(self):
        return "{{.{}}}".format(self)

    def __call__(self, obj=None, set=_flag, dlt=_flag):
        if dlt is not _flag:
            return delattr(obj, self)
        if set is not _flag:
            return setattr(obj, self, set)
        return getattr(obj, self)


def _mydict_init_items_(*args, **kwargs):
    items = ()
    if len(args) == 3:
        space = args[2]
        for k in list(space.keys()):
            if str.startswith(k, '__') and str.endswith(k, '__'):
                del space[k]
        items = space.items()
    elif args and isinstance(args[0], collections.abc.Mapping):
        items = args[0].items()
    elif args and isinstance(args[0], collections.abc.Iterable):
        items = args[0]
    if kwargs:
        items = chain(items, kwargs.items())
    return items


class DefaultSlots(type):
    def __new__(meta, name, bases, attrs):
        if '__slots__' not in attrs:
            attrs['__slots__'] = ()
        return super().__new__(meta, name, bases, attrs)


class DictObject(dict, metaclass=DefaultSlots):
    def __init__(self, *args, **kwargs):
        data = ((k if not isinstance(k, str) else Attribute(k), v) for k, v in _mydict_init_items_(*args, **kwargs))
        super().__init__(data)

    def __repr__(self):
        return "{}({})".format(type(self).__name__, super().__repr__())

    def __getattribute__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")

    def __setattr__(self, name, value):
        self[Attribute(name)] = value

    def __delattr__(self, name):
        try:
            del self[name]
        except KeyError:
            raise AttributeError(name)


class Namespace(DictObject):
    def __init__(self, *args, **kwargs):
        items = _mydict_init_items_(*args, **kwargs)
        data = ((Attribute(k), v) for k, v in items if isinstance(k, str) and str.isidentifier(k))
        super(__class__, type(self)).__init__(self, data)

    def __setattr__(self, name, value):
        if not isinstance(name, str) or not str.isidentifier(name):
            raise ValueError(f"{name} is not a valid identifier")
        self[Attribute(name)] = value

    def __repr__(self):
        attach = __class__.__repr__
        is_orig = False
        if not hasattr(attach, '_seen'):
            is_orig = True
            attach._seen = {}
        elif id(self) in attach._seen:
            return type(self).__name__ + "(...)"
        attach._seen[id(self)] = self
        try:
            it = type(self).items(self)
            body = ', '.join("{}={}".format(a, repr(v)) for a, v in it)
            return "{}({})".format(type(self).__name__, body)
        finally:
            del attach._seen[id(self)]
            if is_orig:
                del attach._seen

    def mycopy(self, copied={}):
        is_orig = not copied
        selfc = copied[id(self)] = type(self)()
        for key, obj in type(self).items(self):
            if isinstance(obj, __class__):
                selfc[key] = copied[id(obj)] if id(obj) in copied else type(obj).mycopy(obj, copied=copied)
            else:
                selfc[key] = obj
        if is_orig:
            copied.clear()
        return selfc

    py = lambda o: {str(k): v for k, v in dict.items(o)}


Namespace.__name__ = '<>'


class NamedNamespace(Namespace):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if len(args) == 3:
            self.__name__ = args[0]

    def __repr__(self):
        attach = __class__.__repr__
        is_orig = False
        if not hasattr(attach, '_seen'):
            is_orig = True
            attach._seen = {}
        elif id(self) in attach._seen:
            return f"<{self.__name__}>(...)"
        attach._seen[id(self)] = self
        try:
            it = type(self).items(self)
            body = ', '.join("{}={}".format(a, repr(v)) for a, v in it if a != '__name__')
            return f"<{self.__name__}>({body})"
        finally:
            del attach._seen[id(self)]
            if is_orig:
                del attach._seen


NamedNamespace.__name__ = '<>'


def copy(obj):
    assert isinstance(obj, Namespace)
    return type(obj).mycopy(obj)


def revise(obj: Namespace, src: dict, revised=set()):
    is_orig = not revised
    revised.add(id(obj))
    for key, item in type(obj).items(obj):
        if isinstance(item, Namespace):
            if id(item) not in revised:
                revise(item, src[key], revised=revised)
        else:
            obj[key] = src[key]
    if is_orig:
        revised.clear()
