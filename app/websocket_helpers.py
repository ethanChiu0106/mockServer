import gzip
from enum import Enum
from typing import Any, Dict, Optional

import msgpack


class OpCode(Enum):
    C2SPing = 1
    S2CPong = 2
    C2SPlayerFlow = 3
    S2CPlayerFlow = 4
    C2SItemFlow = 5
    S2CItemFlow = 6


class C2SPlayerFlow(Enum):
    GetPlayerInfo = 1
    UpdateName = 2
    BindPhone = 3


class C2SItemFlow(Enum):
    GetAllItems = 1
    GetItemById = 2
    CreateItem = 3


def _pack_message(data: dict) -> bytes:
    """
    內部輔助函式，將字典打包成自訂的二進位格式。
    - 如果 'Data' 欄位存在且不為 None，則使用 msgpack 對其進行打包。
    - 使用 msgpack 打包整個字典。
    - 如果打包後的大小 >= 250 位元組，則使用 gzip 進行壓縮。
    """
    # 如果 'data' 欄位存在且其值不為 None，則對其進行打包
    if 'data' in data and data['data'] is not None:
        data['data'] = msgpack.packb(data['data'])

    # 打包整個訊息
    msg_pack = msgpack.packb(data)

    # 如果訊息夠大，則進行壓縮
    if len(msg_pack) >= 250:
        return b'\x01' + gzip.compress(msg_pack)
    else:
        return b'\x00' + msg_pack


def create_ws_response(
    op_code: OpCode,
    sub_code: Optional[int] = None,
    data: Optional[Dict[str, Any]] = None,
    success: bool = True,
    error_code: int = 0,
    error_msg: str = '',
) -> bytes:
    """
    建立一個標準化的 WebSocket 回應，並將其打包和壓縮。

    參數:
        op_code (OpCode): 主要操作碼。
        sub_code (Optional[int]): 次要操作碼。
        data (Optional[Dict[str, Any]]): 回應的資料負載。
        success (bool): 表示操作是否成功的布林值。
        error_code (int): 如果操作失敗，則為特定的錯誤碼。
        error_msg (str): 如果操作失敗，則為描述性的錯誤訊息。

    返回:
        bytes: 用於 WebSocket 的已打包且可能已壓縮的二進位訊息。
    """
    response_dict = {
        'success': success,
        'op_code': op_code.value,
        'data': data,
        'error_code': error_code,
        'error_msg': error_msg,
    }
    if sub_code is not None:
        response_dict['sub_code'] = sub_code
    return _pack_message(response_dict)


def unpack_message(payload: bytes) -> dict:
    """從客戶端到伺服器的自訂二進位格式訊息進行解包。"""
    is_compressed = payload[0]
    raw_data = payload[1:]

    if is_compressed == 1:
        unpacked_data = msgpack.unpackb(gzip.decompress(raw_data))
    else:
        unpacked_data = msgpack.unpackb(raw_data)

    # 注意：客戶端傳來的 data 欄位是小寫 'data'
    if 'data' in unpacked_data and isinstance(unpacked_data['data'], bytes):
        unpacked_data['data'] = msgpack.unpackb(unpacked_data['data'])

    return unpacked_data
