import io,tempfile,json,hashlib
from arrow_copy_readback import verify_file
from pathlib import Path
import pyarrow as pa
import pyarrow.fs as fs

class Sink(io.BytesIO):
    def __init__(self,handler,path):
        super().__init__();self.h=handler;self.path=path
    def close(self):
        if self.closed:return
        data=self.getvalue();self.h.closes+=1
        super().close()
        if self.h.fail=="close":raise OSError("synthetic close failure")
        if self.h.fail=="short":data=data[:-1]
        if self.h.fail=="changed":data=b"X"+data[1:]
        self.h.saved[self.path]=data

class Dest(fs.FileSystemHandler):
    def __init__(self,fail):
        self.fail=fail;self.saved={};self.closes=0;self.sinks=[]
    def get_type_name(self):return "synthetic"
    def normalize_path(self,p):return p
    def get_file_info(self,paths):return [fs.FileInfo(p,fs.FileType.File,size=len(self.saved[p])) if p in self.saved else fs.FileInfo(p,fs.FileType.NotFound) for p in paths]
    def get_file_info_selector(self,*a):raise NotImplementedError
    def create_dir(self,*a):raise NotImplementedError
    def delete_dir(self,*a):raise NotImplementedError
    def delete_dir_contents(self,*a):raise NotImplementedError
    def delete_root_dir_contents(self,*a):raise NotImplementedError
    def delete_file(self,*a):raise NotImplementedError
    def move(self,*a):raise NotImplementedError
    def copy_file(self,*a):raise NotImplementedError
    def open_input_stream(self,p):return pa.BufferReader(self.saved[p])
    def open_input_file(self,p):return pa.BufferReader(self.saved[p])
    def open_output_stream(self,path,metadata):
        s=Sink(self,path);self.sinks.append(s);return pa.PythonFile(s,mode="w")
    def open_append_stream(self,*a):raise NotImplementedError

def main():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"source.txt";p.write_bytes(b"synthetic delivery")
        pin=hashlib.sha256(p.read_bytes()).hexdigest()
        for mode in ("ok","close","short","changed"):
         for threads in (False,True):
          for chunk in (1,3,8):
           h=Dest(mode);dst=fs.PyFileSystem(h);error=None
           try:fs.copy_files(str(p),"received.txt",source_filesystem=fs.LocalFileSystem(),destination_filesystem=dst,use_threads=threads,chunk_size=chunk)
           except Exception as e:error=type(e).__name__
           receipt=verify_file(dst,"received.txt",expected_size=len(p.read_bytes()),expected_sha256=pin)
           actual=h.saved.get("received.txt")==p.read_bytes()
           if (receipt["status"]=="match")!=actual:
            raise AssertionError("read-back differs from fixture evidence")
           rows.append({"mode":mode,"threads":threads,"chunk":chunk,"returned":error is None,
                        "error":error,"closes":h.closes,"committed_exact":actual,"readback":receipt["status"]})
        local=fs.LocalFileSystem()
        before=p.read_bytes()
        normal=verify_file(local,str(p),expected_size=len(before),expected_sha256=pin)
        wrong=verify_file(local,str(p),expected_size=len(before),expected_sha256="0"*64)
        absent=verify_file(local,str(Path(d)/"absent.txt"),expected_size=len(before),expected_sha256=pin)
        invalid=verify_file(local,d,expected_size=len(before),expected_sha256=pin)
        controls={"local":normal["status"],"wrong_hash":wrong["status"],"missing":absent["status"],
                  "directory":invalid["status"],"source_unchanged":before==p.read_bytes()}
        assert controls=={"local":"match","wrong_hash":"different","missing":"missing","directory":"unavailable","source_unchanged":True}
    print(json.dumps({"version":pa.__version__,"cases":rows,"controls":controls},sort_keys=True))


if __name__=="__main__":
    main()
