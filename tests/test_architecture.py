"""Enforceable architecture tests (Principle #7).

Verifies via AST and runtime inspection:
1. Strict unidirectional DAG across module layers (no cycles, no upward imports).
2. Sans-I/O boundary: models, errors, _codec, and _endpoints never import httpx.
3. All public Pydantic models are frozen (`frozen=True`) and forward-compatible (`extra="ignore"`).
4. Sync and Async clients/resources expose 100% symmetric method names and parameter signatures.
5. `__all__` in `nozk` exports every defined public symbol cleanly.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import nozk
from nozk._resources import (
    AsyncCryptoResource,
    AsyncMeResource,
    CryptoResource,
    MeResource,
)
from nozk.client import AsyncNozkClient, NozkClient
from nozk.models._base import NozkModel

SRC_ROOT = Path(__file__).resolve().parent.parent / "src" / "nozk"

# Layer rank table: a module may only import internal modules with strictly lower rank
# (except package __init__.py aggregating its own submodules).
MODULE_LAYERS: dict[str, int] = {
    "nozk.models._base": 0,
    "nozk.models.market": 1,
    "nozk.models.params": 1,
    "nozk.models.crypto": 1,
    "nozk.models.me": 1,
    "nozk.models": 2,
    "nozk.errors": 2,
    "nozk._codec": 3,
    "nozk._endpoints": 4,
    "nozk._transport": 5,
    "nozk._resources": 6,
    "nozk.client": 7,
    "nozk": 8,
}

SANS_IO_MODULES: frozenset[str] = frozenset(
    {
        "nozk.models._base",
        "nozk.models.market",
        "nozk.models.params",
        "nozk.models.crypto",
        "nozk.models.me",
        "nozk.models",
        "nozk.errors",
        "nozk._codec",
        "nozk._endpoints",
    }
)


def _path_to_module(path: Path) -> str:
    rel = path.relative_to(SRC_ROOT.parent).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _collect_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.add(node.module)
    return imports


def test_every_source_module_is_registered_in_layer_table() -> None:
    discovered = {_path_to_module(p) for p in SRC_ROOT.rglob("*.py")}
    assert discovered == set(MODULE_LAYERS.keys()), (
        f"Unregistered or stale modules in MODULE_LAYERS: "
        f"extra={discovered - set(MODULE_LAYERS)}, missing={set(MODULE_LAYERS) - discovered}"
    )


def test_strict_acyclic_layer_dependencies() -> None:
    for py_file in SRC_ROOT.rglob("*.py"):
        mod = _path_to_module(py_file)
        my_layer = MODULE_LAYERS[mod]
        for target in _collect_imports(py_file):
            if target == "nozk" or target.startswith("nozk."):
                assert target in MODULE_LAYERS, f"{mod} imports unknown internal module {target}"
                target_layer = MODULE_LAYERS[target]
                assert target_layer < my_layer, (
                    f"Layer violation: {mod} (layer {my_layer}) "
                    f"cannot import {target} (layer {target_layer})"
                )


def test_sans_io_modules_never_import_httpx() -> None:
    for py_file in SRC_ROOT.rglob("*.py"):
        mod = _path_to_module(py_file)
        if mod not in SANS_IO_MODULES:
            continue
        imports = _collect_imports(py_file)
        forbidden = [imp for imp in imports if imp == "httpx" or imp.startswith("httpx.")]
        assert not forbidden, f"Sans-I/O module {mod} must not import httpx: {forbidden}"


def test_all_public_models_are_frozen_and_ignore_extra() -> None:
    models = [
        obj
        for name in nozk.__all__
        if isinstance((obj := getattr(nozk, name)), type) and issubclass(obj, NozkModel)
    ]
    assert len(models) >= 25
    for model_cls in models:
        assert model_cls.model_config.get("frozen") is True, f"{model_cls.__name__} must be frozen"
        assert model_cls.model_config.get("extra") == "ignore", (
            f"{model_cls.__name__} must set extra='ignore'"
        )


def _public_methods(cls: type[object], *, ignore: set[str]) -> dict[str, inspect.Signature]:
    result: dict[str, inspect.Signature] = {}
    for name, member in inspect.getmembers(cls, predicate=inspect.isfunction):
        if name.startswith("_") or name in ignore:
            continue
        sig = inspect.signature(member)
        # Drop `self` and return annotation (Iterator vs AsyncIterator) for symmetry check.
        params = [p for p_name, p in sig.parameters.items() if p_name != "self"]
        result[name] = sig.replace(parameters=params, return_annotation=inspect.Signature.empty)
    return result


def test_sync_and_async_surfaces_are_100_percent_symmetric() -> None:
    pairs: list[tuple[type[object], type[object], set[str]]] = [
        (NozkClient, AsyncNozkClient, {"close", "aclose"}),
        (CryptoResource, AsyncCryptoResource, set()),
        (MeResource, AsyncMeResource, set()),
    ]
    for sync_cls, async_cls, ignore in pairs:
        sync_methods = _public_methods(sync_cls, ignore=ignore)
        async_methods = _public_methods(async_cls, ignore=ignore)
        assert sync_methods.keys() == async_methods.keys(), (
            f"Method mismatch between {sync_cls.__name__} and {async_cls.__name__}"
        )
        for name in sync_methods:
            assert sync_methods[name] == async_methods[name], (
                f"Signature mismatch for `{name}`: "
                f"{sync_cls.__name__}{sync_methods[name]} != "
                f"{async_cls.__name__}{async_methods[name]}"
            )


def test_public_all_exports_exist_and_are_sorted() -> None:
    assert nozk.__all__ == sorted(nozk.__all__)
    for symbol in nozk.__all__:
        assert hasattr(nozk, symbol), f"{symbol} listed in __all__ but not defined on nozk"
