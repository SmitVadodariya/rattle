"""Prepare compiler capture on the pinned compiler artifacts; no fork source edited."""
from pathlib import Path
import sys
p,d,rattle=map(Path,sys.argv[1:])
d.mkdir(exist_ok=True)
original=(p/'universal/tools/stage-five-iterator.sh').read_text()
pre=original.split('phase=measure-original-and-core\n')[0]
assert len(pre)<len(original) and 'phase=library-MIR' in pre
pre=pre.replace('$(git rev-parse HEAD) == "$GITHUB_SHA"','$(git rev-parse HEAD) == "9956ed0e130650c6f55972c27ff627444f58354b"')
pre=pre.replace('receipt=$RUNNER_TEMP/stage5-040-iterator','receipt=$RUNNER_TEMP/k24-receipt')
old='"$repo/universal/tools/stage-five-iterator-reader.rt"'
assert pre.count(old)==1
pre=pre.replace(old,'"$K24/reader.rt"')
source=(p/'universal/tools/stage-five-iterator-reader.rt').read_text()
old='!matches!(args[3].as_str(),"scalar040::main" | "iterfixture::take7")'
assert source.count(old)==1
source=source.replace(old,'args[3].as_str().len()>500')
anchor='    let family=args[1].as_str()=="family"'
i=source.find(anchor);assert i>0
source=source[:i]+'''    if args[1].as_str()=="decl" && args.len()==4 {
        for d in unit.declarations() {
            let name=d.name();
            let name=name.as_str();
            if name==args[3].as_str() {
                println!("definition={name}\\titem={}\\ttyped={:?}",d.id().to_bits(),d.item().get());
                return Ok(());
            }
        }
        return Err(String::from("missing exact declaration"));
    }
'''+source[i:]
(d/'reader.rt').write_text(source)
(d/'capture.sh').write_text(pre+rattle.read_text())
(d/'observe.rt').write_bytes((rattle.parent/'observe.rt').read_bytes())
