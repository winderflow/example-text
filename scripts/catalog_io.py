"""Read and regenerate either compressed repository indexes or plain exports."""
import gzip
from pathlib import Path


def index_path(path):
    compressed = Path(str(path) + '.gz')
    return compressed if compressed.is_file() else path


def open_index(path, mode='r', **options):
    target = index_path(path)
    if target.suffix == '.gz':
        return gzip.open(target, mode + 't', compresslevel=6, **options)
    return target.open(mode, **options)
