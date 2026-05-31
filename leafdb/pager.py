from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import os
import struct

PAGE_SIZE = 4096
MAGIC = b"PDB1"
HEADER_FMT = "<4sIII"  # magic, page_size, root_page, next_page
HEADER_SIZE = struct.calcsize(HEADER_FMT)


@dataclass
class Header:
    page_size: int = PAGE_SIZE
    root_page: int = 1
    next_page: int = 2


class Pager:
    def __init__(self, path: str, cache_size: int = 128):
        self.path = path
        self.cache_size = cache_size
        self.cache: OrderedDict[int, bytearray] = OrderedDict()
        self.dirty: set[int] = set()
        self.fd = None
        self.header = Header()

    def open(self) -> None:
        new_file = not os.path.exists(self.path)
        self.fd = open(self.path, "r+b" if not new_file else "w+b")
        if new_file or os.path.getsize(self.path) == 0:
            self._init_file()
        else:
            self._read_header()

    def _init_file(self) -> None:
        assert self.fd is not None
        self.fd.seek(0)
        header = struct.pack(HEADER_FMT, MAGIC, PAGE_SIZE, 1, 2)
        page0 = bytearray(PAGE_SIZE)
        page0[: len(header)] = header
        self.fd.write(page0)
        root = bytearray(PAGE_SIZE)
        self.fd.write(root)
        self.fd.flush()

    def _read_header(self) -> None:
        raw = self.read_page(0)
        magic, ps, root, nxt = struct.unpack(HEADER_FMT, raw[:HEADER_SIZE])
        if magic != MAGIC:
            raise ValueError("Invalid database file")
        self.header = Header(ps, root, nxt)

    def write_header(self) -> None:
        raw = bytearray(PAGE_SIZE)
        raw[:HEADER_SIZE] = struct.pack(
            HEADER_FMT,
            MAGIC,
            self.header.page_size,
            self.header.root_page,
            self.header.next_page,
        )
        self.write_page(0, raw)

    def read_page(self, page_id: int) -> bytearray:
        if page_id in self.cache:
            self.cache.move_to_end(page_id)
            return bytearray(self.cache[page_id])
        assert self.fd is not None
        self.fd.seek(page_id * PAGE_SIZE)
        data = self.fd.read(PAGE_SIZE)
        if len(data) < PAGE_SIZE:
            data = data + b"\x00" * (PAGE_SIZE - len(data))
        page = bytearray(data)
        self._cache_put(page_id, page)
        return bytearray(page)

    def write_page(self, page_id: int, data: bytearray) -> None:
        if len(data) != PAGE_SIZE:
            raise ValueError("Page size mismatch")
        self._cache_put(page_id, bytearray(data))
        self.dirty.add(page_id)

    def allocate_page(self) -> int:
        page_id = self.header.next_page
        self.header.next_page += 1
        self.write_page(page_id, bytearray(PAGE_SIZE))
        return page_id

    def flush(self) -> None:
        assert self.fd is not None
        self.write_header()
        for page_id in sorted(self.dirty):
            data = self.cache.get(page_id, bytearray(PAGE_SIZE))
            self.fd.seek(page_id * PAGE_SIZE)
            self.fd.write(data)
        self.fd.flush()
        os.fsync(self.fd.fileno())
        self.dirty.clear()

    def close(self) -> None:
        if self.fd:
            self.flush()
            self.fd.close()
            self.fd = None

    def _cache_put(self, page_id: int, page: bytearray) -> None:
        self.cache[page_id] = page
        self.cache.move_to_end(page_id)
        while len(self.cache) > self.cache_size:
            evicted_id, evicted_page = self.cache.popitem(last=False)
            if evicted_id in self.dirty and self.fd:
                self.fd.seek(evicted_id * PAGE_SIZE)
                self.fd.write(evicted_page)
                self.dirty.remove(evicted_id)
