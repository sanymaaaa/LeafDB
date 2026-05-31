from __future__ import annotations

from dataclasses import dataclass, field
import json
from typing import Any

from .pager import PAGE_SIZE, Pager

MAX_KEYS = 32


@dataclass
class Node:
    is_leaf: bool = True
    keys: list[int] = field(default_factory=list)
    values: list[dict[str, Any]] = field(default_factory=list)
    children: list[int] = field(default_factory=list)


class BTree:
    def __init__(self, pager: Pager, root_page: int):
        self.pager = pager
        self.root_page = root_page
        root = self._load_node(root_page)
        if not root.keys and not root.children and not root.values:
            self._store_node(root_page, Node(is_leaf=True))

    def insert(self, key: int, value: dict[str, Any]) -> None:
        root = self._load_node(self.root_page)
        if len(root.keys) >= MAX_KEYS:
            new_root_page = self.pager.allocate_page()
            new_root = Node(is_leaf=False, children=[self.root_page])
            self._split_child(new_root, new_root_page, 0)
            self.root_page = new_root_page
            self.pager.header.root_page = new_root_page
            self._insert_nonfull(new_root, new_root_page, key, value)
        else:
            self._insert_nonfull(root, self.root_page, key, value)

    def search(self, key: int) -> dict[str, Any] | None:
        return self._search(self.root_page, key)

    def scan(self) -> list[tuple[int, dict[str, Any]]]:
        out: list[tuple[int, dict[str, Any]]] = []
        self._scan(self.root_page, out)
        return out

    def update(self, key: int, value: dict[str, Any]) -> bool:
        node, page, idx = self._find(self.root_page, key)
        if node is None:
            return False
        node.values[idx] = value
        self._store_node(page, node)
        return True

    def delete(self, key: int) -> bool:
        node, page, idx = self._find(self.root_page, key)
        if node is None:
            return False
        node.keys.pop(idx)
        node.values.pop(idx)
        self._store_node(page, node)
        return True

    def _search(self, page_id: int, key: int):
        node = self._load_node(page_id)
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        if node.is_leaf:
            if i < len(node.keys) and node.keys[i] == key:
                return node.values[i]
            return None
        child = node.children[i]
        return self._search(child, key)

    def _insert_nonfull(self, node: Node, page_id: int, key: int, value: dict[str, Any]) -> None:
        i = len(node.keys) - 1
        if node.is_leaf:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            if i >= 0 and node.keys[i] == key:
                node.values[i] = value
            else:
                node.keys.insert(i + 1, key)
                node.values.insert(i + 1, value)
            self._store_node(page_id, node)
            return

        while i >= 0 and key < node.keys[i]:
            i -= 1
        i += 1
        child_page = node.children[i]
        child = self._load_node(child_page)
        if len(child.keys) >= MAX_KEYS:
            self._split_child(node, page_id, i)
            node = self._load_node(page_id)
            if key > node.keys[i]:
                i += 1
            child_page = node.children[i]
            child = self._load_node(child_page)
        self._insert_nonfull(child, child_page, key, value)

    def _split_child(self, parent: Node, parent_page: int, index: int) -> None:
        child_page = parent.children[index]
        child = self._load_node(child_page)
        mid = len(child.keys) // 2
        right_page = self.pager.allocate_page()

        if child.is_leaf:
            right = Node(
                is_leaf=True,
                keys=child.keys[mid:],
                values=child.values[mid:],
            )
            left_keys = child.keys[:mid]
            left_vals = child.values[:mid]
            sep_key = right.keys[0]
            child.keys, child.values = left_keys, left_vals
        else:
            right = Node(
                is_leaf=False,
                keys=child.keys[mid + 1 :],
                children=child.children[mid + 1 :],
            )
            sep_key = child.keys[mid]
            child.keys = child.keys[:mid]
            child.children = child.children[: mid + 1]

        parent.keys.insert(index, sep_key)
        parent.children.insert(index + 1, right_page)
        self._store_node(child_page, child)
        self._store_node(right_page, right)
        self._store_node(parent_page, parent)

    def _find(self, page_id: int, key: int):
        node = self._load_node(page_id)
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        if node.is_leaf:
            if i < len(node.keys) and node.keys[i] == key:
                return node, page_id, i
            return None, None, None
        return self._find(node.children[i], key)

    def _scan(self, page_id: int, out):
        node = self._load_node(page_id)
        if node.is_leaf:
            out.extend(zip(node.keys, node.values))
            return
        for child in node.children:
            self._scan(child, out)

    def _load_node(self, page_id: int) -> Node:
        raw = self.pager.read_page(page_id)
        body = bytes(raw).rstrip(b"\x00")
        if not body:
            return Node()
        d = json.loads(body.decode("utf-8"))
        return Node(**d)

    def _store_node(self, page_id: int, node: Node) -> None:
        payload = json.dumps({
            "is_leaf": node.is_leaf,
            "keys": node.keys,
            "values": node.values,
            "children": node.children,
        }, separators=(",", ":")).encode("utf-8")
        if len(payload) > PAGE_SIZE:
            raise ValueError("Node too large for page")
        page = bytearray(PAGE_SIZE)
        page[: len(payload)] = payload
        self.pager.write_page(page_id, page)
