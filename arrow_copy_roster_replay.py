"""Actual directory copy of invented Parquet partitions to a local memory fixture."""
import hashlib
import io
import json
import tempfile
from pathlib import Path
import pyarrow as pa
import pyarrow.fs as fs
import pyarrow.parquet as pq
from arrow_copy_readback import verify_roster
from arrow_copy_readback_replay import Dest


class BatchSink(io.BytesIO):
    def __init__(self, handler, path):
        super().__init__(); self.h=handler; self.path=path
    def close(self):
        if self.closed:
            return
        data=self.getvalue(); super().close()
        self.h.closes+=1
        mode=self.h.fail if self.path.endswith("/part-2.parquet") else "ok"
        if mode=="close":
            raise OSError("synthetic destination close failure")
        if mode=="short":
            data=data[:-1]
        if mode=="changed":
            data=bytes([data[0]^1])+data[1:]
        self.h.saved[self.path]=data


class DirectoryDest(Dest):
    def __init__(self, mode):
        super().__init__(mode); self.dirs=set()
    def create_dir(self, path, recursive=True):
        self.dirs.add(path)
    def get_file_info(self, paths):
        return [fs.FileInfo(p,fs.FileType.Directory) if p in self.dirs else
                fs.FileInfo(p,fs.FileType.File,size=len(self.saved[p])) if p in self.saved else
                fs.FileInfo(p,fs.FileType.NotFound) for p in paths]
    def open_output_stream(self,path,metadata):
        sink=BatchSink(self,path);self.sinks.append(sink);return pa.PythonFile(sink,mode="w")


def replay():
    results=[]
    with tempfile.TemporaryDirectory() as d:
        source=Path(d)/"source";source.mkdir()
        items={}
        for i in range(4):
            name=f"part-{i}.parquet"
            p=source/name
            pq.write_table(pa.table({"id":[i*3+j for j in range(3)],"value":[i,i+1,i+2]}),p)
            items[name]=p.read_bytes()
        plan=[{"path":"received/"+name,"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
              for name,raw in items.items()]
        for mode in ("ok","close","short","changed"):
            for threads in (False,True):
                h=DirectoryDest(mode);dst=fs.PyFileSystem(h);error=None
                try:
                    fs.copy_files(str(source),"received",source_filesystem=fs.LocalFileSystem(),
                                  destination_filesystem=dst,use_threads=threads,chunk_size=29)
                except Exception as e:
                    error=type(e).__name__
                receipt=verify_roster(dst,plan)
                exact=sum(h.saved.get("received/"+n)==raw for n,raw in items.items())
                if receipt["counts"]["match"]!=exact or receipt["all_match"]!=(exact==4):
                    raise AssertionError("roster disagrees with receiver evidence")
                results.append({"mode":mode,"threads":threads,"copy_returned":error is None,
                                "error":error,"closes":h.closes,"exact_files":exact,
                                "all_match":receipt["all_match"],"counts":receipt["counts"]})
        if any((source/n).read_bytes()!=raw for n,raw in items.items()):
            raise AssertionError("source changed")
    return {"version":pa.__version__,"cases":results}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True))
