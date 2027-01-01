"""Exact top-level Parquet column identity, using bounded-size Arrow batches.

This intentionally reads every column before selecting by verified ordinal.
It is not a pushdown optimization. The caller owns the ParquetFile.
"""
from collections.abc import Sequence


def literal_ordinals(schema_names, requested):
    if isinstance(schema_names, str) or isinstance(requested, str):
        raise ValueError("pass sequences of exact field names, not a string")
    if not isinstance(schema_names, Sequence) or not isinstance(requested, Sequence):
        raise ValueError("field names must be sequences")
    if any(type(v) is not str for v in (*schema_names, *requested)):
        raise ValueError("field names must be strings")
    if not requested or len(set(requested)) != len(requested):
        raise ValueError("request must contain distinct nonempty selection of fields")
    if len(set(schema_names)) != len(schema_names):
        raise ValueError("duplicate exact source names are ambiguous")
    by_name = {name: i for i, name in enumerate(schema_names)}
    try:
        return [by_name[name] for name in requested]
    except KeyError as exc:
        raise ValueError("unknown exact top-level field") from exc


def iter_literal_batches(parquet_file, requested, *, batch_size=65536, row_groups=None):
    """Yield selected batches in requested order; no dotted-name pushdown.

    All source columns are decoded, but no complete table is accumulated
    here. Batch size is a row-count hint, not a byte/memory guarantee.
    No mutation, network, or provider inference is performed.
    """
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer")
    expected = parquet_file.schema_arrow
    positions = literal_ordinals(expected.names, requested)
    groups = None
    if row_groups is not None:
        if not isinstance(row_groups, Sequence) or isinstance(row_groups, str):
            raise ValueError("row_groups must be an explicit sequence")
        groups = list(row_groups)
        if any(type(i) is not int or not 0 <= i < parquet_file.num_row_groups for i in groups):
            raise ValueError("invalid row-group index")
        if len(groups) != len(set(groups)):
            raise ValueError("repeated row groups are ambiguous")
    for batch in parquet_file.iter_batches(batch_size=batch_size, row_groups=groups):
        if not batch.schema.equals(expected, check_metadata=False):
            raise ValueError("source batch schema does not match file schema")
        yield batch.select(positions)
