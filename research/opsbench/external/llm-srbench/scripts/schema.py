import glob, os
import pyarrow.parquet as pq
import h5py
D = 'D:/worldparts-data/external/llm-srbench-data'
for f in sorted(glob.glob(D + '/data/*.parquet')):
    m = pq.ParquetFile(f)
    print(os.path.basename(f), 'rows', m.metadata.num_rows)
    for fld in m.schema_arrow:
        print('   ', fld.name, fld.type)
h = h5py.File(D + '/lsr_bench_data.hdf5', 'r')
def show(name, obj):
    depth = name.count('/')
    if depth <= 2:
        print(name, type(obj).__name__, getattr(obj, 'shape', ''), getattr(obj, 'dtype', ''))
h.visititems(show)
