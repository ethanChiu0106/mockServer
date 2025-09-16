
import gzip
import msgpack
import logging
from enum import Enum

class OpCode(Enum):
    C2SPing = 10
    S2CPong = 11
    C2SPlayerFlow = 14
    S2CPlayerFlow = 15

class C2SPlayerFlow(Enum):
    GetPlayerInfo = 1
    UpdateName = 8

def pack_message(data: dict) -> bytes:
    """Packs a dictionary into the custom binary format for server-to-client messages."""
    if 'data' in data and data['data'] is not None:
        data['data'] = msgpack.packb(data['data'])
    
    msg_pack = msgpack.packb(data)
    
    if len(msg_pack) >= 250:
        return b'\x01' + gzip.compress(msg_pack)
    else:
        return b'\x00' + msg_pack

def unpack_message(payload: bytes) -> dict:
    """Unpacks a custom binary format message from client-to-server."""
    is_compressed = payload[0]
    raw_data = payload[1:]

    if is_compressed == 1:
        unpacked_data = msgpack.unpackb(gzip.decompress(raw_data))
    else:
        unpacked_data = msgpack.unpackb(raw_data)

    if 'data' in unpacked_data and isinstance(unpacked_data['data'], bytes):
        unpacked_data['data'] = msgpack.unpackb(unpacked_data['data'])
        
    return unpacked_data
