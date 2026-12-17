import h5py
h = h5py.File('D:/worldparts-data/external/llm-srbench-data/lsr_bench_data.hdf5', 'r')
print('top:', list(h.keys()))
print('lsr_synth:', list(h['lsr_synth'].keys()))
for dom in h['lsr_synth']:
    g = h['lsr_synth'][dom]
    print(dom, len(g), 'problems')
    first = sorted(g.keys())[0]
    def show(name, obj):
        print('   ', first + '/' + name, type(obj).__name__, getattr(obj, 'shape', ''), getattr(obj, 'dtype', ''))
    g[first].visititems(show)
    print('   attrs:', dict(g[first].attrs))
