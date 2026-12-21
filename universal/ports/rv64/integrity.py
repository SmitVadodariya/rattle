"""Strict JSON and immutable compiler capsule identifiers shared by the RV64 port."""
from hashlib import sha256
import json

WIRE='rattle.typed-mir'
TARGET='rv64-linux-lp64d'
COMMIT='3237c1496bb7566637d2bacf51c67d8c984d4e56'
COMPILER='f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0'
COMPILER_ARCHIVE='296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497'
REGISTRY='rattle.typed-mir.provenance'
PT={'nonnull','raw_pointer'}
TYPE={'u8','u32','unit','uword',*PT}
C={'u8':'u8','u32':'u32','unit':'u32','uword':'up','nonnull':'up','raw_pointer':'up'}
WORD=(1<<64)-1
U32_MAX=(1<<32)-1


class Refused(ValueError):
    pass


def need(check,why):
    if not check:
        raise Refused(why)


def digest(data):
    return sha256(data).hexdigest()


def dictionary(pairs):
    v={}
    for k,x in pairs:
        need(k not in v,'duplicate JSON key')
        v[k]=x
    return v


def j(line):
    try:
        return json.loads(line,object_pairs_hook=dictionary,
                          parse_constant=lambda _: need(False,'non-finite JSON'))
    except (UnicodeError,json.JSONDecodeError) as e:
        raise Refused('invalid JSON record') from e


def keys(rec,expected):
    need(type(rec) is dict and set(rec)==set(expected.split()),'unexpected/missing record keys')
    return rec


def integer(x,high,why='integer out of range'):
    need(type(x) is int and 0<=x<=high,why)
    return x


