"""Observe mapping-key collapse and coercion in the installed PyYAML SafeLoader."""
import argparse
import json
import math
from pathlib import Path

MAX_BYTES=1024*1024
MAX_EVENTS=50000
MAX_DEPTH=32
PREFIX="tag:yaml.org,2002:"
SCALAR={PREFIX+x for x in ("str","bool","int","float","null","timestamp")}
COLLECTION={PREFIX+"map",PREFIX+"seq"}

def review(raw, *, string_keys=False):
    import yaml
    from yaml.events import AliasEvent, CollectionStartEvent, CollectionEndEvent, DocumentStartEvent
    from yaml.nodes import MappingNode, SequenceNode, ScalarNode
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES:
        raise ValueError("expected bounded UTF-8 input")
    data=raw.decode("utf-8","strict")
    depth=docs=0
    for i,event in enumerate(yaml.parse(data,Loader=yaml.SafeLoader)):
        if i>=MAX_EVENTS:
            raise ValueError("event budget exceeded")
        if isinstance(event,AliasEvent) or getattr(event,"anchor",None) is not None:
            raise ValueError("aliases and anchors outside review scope")
        if isinstance(event,DocumentStartEvent):
            docs+=1
            if docs>1:
                raise ValueError("only one YAML document supported")
        if isinstance(event,CollectionStartEvent):
            depth+=1
            if depth>MAX_DEPTH:
                raise ValueError("nesting limit exceeded")
        elif isinstance(event,CollectionEndEvent):
            depth-=1
    loader=yaml.SafeLoader(data)
    try:
        root=loader.get_single_node()
        if root is None:
            raise ValueError("empty document")
        maps=[]
        def visit(node):
            if isinstance(node,ScalarNode):
                if node.tag not in SCALAR:
                    raise ValueError("unsupported scalar tag")
            elif isinstance(node,MappingNode) and node.tag==PREFIX+"map":
                maps.append(node)
                for key,value in node.value:
                    if not isinstance(key,ScalarNode) or key.tag not in SCALAR:
                        raise ValueError("complex/merge/custom keys outside scope")
                    visit(key);visit(value)
            elif isinstance(node,SequenceNode) and node.tag==PREFIX+"seq":
                for child in node.value:
                    visit(child)
            else:
                raise ValueError("unsupported node")
        visit(root)
        # Construct only safe standard tags after the bounded tree is checked.
        native_root=loader.construct_object(root,deep=True)
        def reachable_entries(value):
            if isinstance(value,dict):
                return len(value)+sum(reachable_entries(v) for v in value.values())
            if isinstance(value,list):
                return sum(reachable_entries(v) for v in value)
            return 0
        rows=[]
        totals={"source_entries":0,"native_entries":0,"non_string_keys":0,"collision_groups":0}
        def loc(node,key):
            return {"line":node.start_mark.line+1,"column":node.start_mark.column+1,
                    "resolved_tag":node.tag.removeprefix(PREFIX),"python_type":type(key).__name__}
        for node in maps:
            native=loader.construct_object(node,deep=True)
            groups={}
            coerced=[]
            for keynode,_ in node.value:
                key=loader.construct_object(keynode,deep=True)
                if isinstance(key,float) and not math.isfinite(key):
                    raise ValueError("nonfinite key outside review scope")
                mark=loc(keynode,key)
                if type(key) is not str:
                    coerced.append(mark)
                groups.setdefault(key,[]).append(mark)
            if len(groups)!=len(native):
                raise ValueError("native mapping size did not agree with grouped keys")
            collisions=[g for g in groups.values() if len(g)>1]
            totals["source_entries"]+=len(node.value)
            totals["native_entries"]+=len(native)
            totals["non_string_keys"]+=len(coerced)
            totals["collision_groups"]+=len(collisions)
            if collisions or coerced:
                rows.append({"mapping_line":node.start_mark.line+1,
                             "mapping_column":node.start_mark.column+1,
                             "source_entries":len(node.value),"native_entries":len(native),
                             "collision_groups":collisions,"non_string_keys":coerced})
        matches=totals["collision_groups"]==0 and (not string_keys or totals["non_string_keys"]==0)
        return {"scope":"installed_pyyaml_safeloader_scalar_mapping_keys","pyyaml":yaml.__version__,
                "string_keys_required":string_keys,"matches":matches,**totals,
                "reachable_native_entries":reachable_entries(native_root),"findings":rows}
    finally:
        loader.dispose()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("yaml",type=Path);p.add_argument("--string-keys",action="store_true")
    args=p.parse_args()
    try:
        import yaml
        with args.yaml.open("rb") as file:
            data=file.read(MAX_BYTES+1)
        result=review(data,string_keys=args.string_keys)
    except ImportError:
        p.exit(2,"PyYAML is required for this optional review\n")
    except (OSError,ValueError,TypeError,OverflowError,RecursionError,yaml.YAMLError):
        p.exit(2,"review unavailable for this document\n")
    print(json.dumps(result,indent=2))
    return int(not result["matches"])

if __name__=="__main__":
    raise SystemExit(main())
