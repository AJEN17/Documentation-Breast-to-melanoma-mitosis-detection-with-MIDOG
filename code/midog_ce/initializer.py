"""Weights-only reader for the single official legacy ResNet-18 tar snapshot."""
from collections import OrderedDict
from hashlib import sha256
from io import BytesIO
import math
import pickle
import struct
import tarfile

import torch

SIZE = 46_827_520
DIGEST = "5c106cde386e87d4033832f2996f5493238eda96ccf559d1d62760c4de0613f8"


class FloatStorage:
    pass


class FloatTensor:
    pass


class LegacyParameter:
    def __setstate__(self, state):
        if not (type(state) is tuple and len(state) == 5 and type(state[0]) is torch.Tensor
                and state[1:] == (None, None, True, False)):
            raise ValueError("Unexpected initializer parameter state")
        self.tensor = state[0]


class WeightsOnly(pickle.Unpickler):
    def __init__(self, stream, tensors=None):
        super().__init__(stream)
        self.tensors = {} if tensors is None else tensors

    def find_class(self, module, name):
        allowed = {
            ("torch", "FloatTensor"): FloatTensor,
            ("torch", "FloatStorage"): FloatStorage,
            ("torch.nn.parameter", "Parameter"): LegacyParameter,
            ("collections", "OrderedDict"): OrderedDict,
        }
        if (module, name) not in allowed:
            raise ValueError("Unexpected initializer pickle global")
        return allowed[module, name]

    def persistent_load(self, key):
        if type(key) is not str or not key.isascii() or not key.isdecimal():
            raise ValueError("Unexpected initializer tensor reference")
        return self.tensors[int(key)]


def integers(stream, count=1, code="q"):
    fmt = "<" + code * count
    return struct.unpack(fmt, stream.read(struct.calcsize(fmt)))


def load_initializer(path):
    # Digest and parsing use the identical bounded immutable byte snapshot.
    with path.open("rb") as handle:
        snapshot = handle.read(SIZE + 1)
    if len(snapshot) != SIZE or sha256(snapshot).hexdigest() != DIGEST:
        raise ValueError("Official initializer identity mismatch")
    with tarfile.open(fileobj=BytesIO(snapshot), mode="r:") as archive:
        members = archive.getmembers()
        if ({m.name: m.size for m in members} !=
                {"sys_info": 116, "pickle": 5885, "tensors": 8019, "storages": 46801661}
                or len(members) != 4 or not all(m.isfile() for m in members)):
            raise ValueError("Unexpected initializer archive layout")
        storages = {}
        stream = archive.extractfile("storages")
        if WeightsOnly(stream).load() != 102:
            raise ValueError("Unexpected initializer storage count")
        for _ in range(102):
            key, location, kind = WeightsOnly(stream).load()
            count, = integers(stream)
            if location != "cpu" or kind is not FloatStorage or key in storages or not 0 < count <= SIZE // 4:
                raise ValueError("Unexpected initializer storage")
            data = bytearray(stream.read(4 * count))
            if len(data) != count * 4:
                raise ValueError("Truncated initializer storage")
            storages[key] = torch.frombuffer(data, dtype=torch.float32)
        if WeightsOnly(stream).load() != [] or stream.read(1):
            raise ValueError("Unexpected initializer storage views")

        tensors = {}
        stream = archive.extractfile("tensors")
        if WeightsOnly(stream).load() != 102:
            raise ValueError("Unexpected initializer tensor count")
        for _ in range(102):
            key, storage, kind = WeightsOnly(stream).load()
            dims, _legacy_padding = integers(stream, 2, "i")
            if kind is not FloatTensor or key in tensors or not 1 <= dims <= 4:
                raise ValueError("Unexpected initializer tensor rank or kind")
            shape, strides = integers(stream, dims), integers(stream, dims)
            offset, = integers(stream)
            buffer = storages[storage]
            if (offset != 0 or min(shape) <= 0 or math.prod(shape) != len(buffer)
                    or strides != tuple(math.prod(shape[i+1:]) for i in range(dims))):
                raise ValueError("Unexpected initializer tensor layout")
            tensors[key] = buffer.reshape(shape)
        if stream.read(1):
            raise ValueError("Trailing initializer tensor bytes")

        stream = archive.extractfile("pickle")
        state = WeightsOnly(stream, tensors).load()
        if type(state) is not OrderedDict or len(state) != 102 or stream.read(1):
            raise ValueError("Unexpected initializer state dictionary")
        result = OrderedDict((k, v.tensor if type(v) is LegacyParameter else v) for k, v in state.items())
        if not all(type(k) is str and type(v) is torch.Tensor and torch.isfinite(v).all() for k, v in result.items()):
            raise ValueError("Unexpected initializer tensor contents")
        return result
