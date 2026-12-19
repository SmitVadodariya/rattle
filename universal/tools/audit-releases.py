"""Read historical GitHub releases without executing or extracting their contents."""
import hashlib
import json
import os
import re
import io
import zipfile
from unittest.mock import patch
from pathlib import Path
import subprocess
import tarfile
import tempfile


# Retain previously observed hashes even if both release assets change.
PINNED = {
    "research-evidence-50458085283-1": "07c929003828cf92725d6a1ea848bcd2c5dd7cbc881c9d0823393ea7589b2789",
    "research-evidence-50458096676-1": "351241b4c6a3c2b127fdbe4986ea07fb68a86b736728a6be7e82f8e20533db0e",
    "research-evidence-50458269106-1": "9c842e04ea0d357d4e5152c6bf80d71d0aaef4604411632db17de32f3d57e81a",
    "research-evidence-50459451176-1": "a32a0210441b1f21ae3c89cf8730de92bddf15aa3b0e27eb31bad457557bb910",
    "research-evidence-50459836835-1": "86142a353bdf14fd6e1a2dda15815d4859148b99f2beb4f8eeeeb4705b202664",
    "research-evidence-50459885545-1": "cf429f412cecba120c04f2c4698c6bf612bc4ae1dbd454e7f23934b4109bca8a",
    "research-evidence-50459969493-1": "eafc168032160642d0b8d3311a6f692e4258b35ff65e14b8ab5d7b37b5e12e4c",
    "research-evidence-50459996851-1": "ea8ca5777123d54bc3a44f522563a812d3190a71a21e2eb3c21291dc8acc23c7",
    "research-evidence-50459999612-1": "a13fddd00d4ab45de3ee191c296268af7194c132c8b1b0a9d7136d9eb5ea5497",
    "research-evidence-50460197527-1": "766bb165cfc9e0ad88335cb6f884d952a13c64003bbdf68b07b3b0a5d160388d",
    "research-evidence-50460309453-1": "e4ee9aac0a86373cd769a294ae26fc7f4b421fee81b8769ea892c436f7a18850",
    "research-evidence-50460962795-1": "2c1926e780e93fe4516dbd9d6b218dac40fd2c8158d18707db8e2dcd25cc4d82",
    "research-evidence-50461265318-1": "ee1e87b72b147e46460ef958fd24e0fee22dc39c027f47dc49836e2a1a5b1116",
    "research-evidence-50461740653-1": "a41e9f29512bfba16404b75840a0be52bc9b3e1c3aa23d7a066dfb5c76d6ecbb",
    "research-evidence-50462035627-1": "7c4f057dfc2a9f9d65ca6308b93cf3fe1429a8644b8f9abd68488988aaa7cfe8",
    "research-evidence-50462323954-1": "374ec566bde1bfa23391f29a9534815fc61930d31863532b97b1c677f47c27a9",
    "research-evidence-50462984091-1": "b4c9768038541edff181045e0ee69d8a89b8840136ddd2eb9d4e8862823ef8e6",
    "research-evidence-50463110872-1": "c84722411381a21181c813408741335a80f5c6c046a3fb6c2d2097ad8157251b",
    "research-evidence-50463409424-1": "28870e358b42b2912f210d3792636ba3090ee6725ba6497a300cbcd223ceef14",
    "research-evidence-50468731614-1": "e86547711ac9ff749df411352f3c573939e2f20b41e586b2e6bb8ea15ffdf1f3",
    "research-evidence-50475848697-1": "d87d61562ccdf90f8dfaf6b22624095647ecb1d6eb1dd0283d071b159d3c48da"
}
QUARANTINE = "research-evidence-50475599195-1"


ADDITIONAL = {
    "research-evidence-50475599195-1": "07751e71dc43f157b228c10924011cdf0604ef90e73cb712f64d066aa966a893",
    "research-evidence-50476016133-1": "c9656892bcebf542069cefb2162945e25031ab4ec03667373e4fc6de8d4a25e3",
    "research-evidence-50476127590-1": "8a9dd4dc75267eaaa70c83e2b1f8f53e0ba3e8aac395fea5de1fd19c2a0180d0",
    "research-evidence-50476230652-1": "67f5c4d8c007d294df3578f3f08ca7a6d83e79cdf9a65f6f88a8b38528353911",
    "research-evidence-50476448770-1": "2b6741f9eb239c91932af869cd98ae4564010894de9bade8561ee27feae09cf3",
    "research-evidence-50477628245-1": "4f6ef24337f9dc509149f66d59740d51a7e55b29e4aaf5d1c0bbca10cac9fb2d",
    "research-evidence-50477820745-1": "210742b249114425d7d49092cb850b1ac9a89dce71aaea7811d114aa8f0cb05d",
    "research-evidence-50482432921-1": "9e2cea380a6b5b72c7fcc0e92898f1b737c603f729e6b8cb0eb9d5d74fc278d9",
    "research-evidence-50482435485-1": "560288a12231a4f087c3270d0f2289f4a73a2cd8dabbf4850d20af4a1f018199"
}
ABI = "research-evidence-50477306319-1.zip"
ARM = "native-arm-50477306319-1.zip"
PROOF = "scalar-proof-50476846668-1.zip"
RECOVERED = {
    "division-50508228622-1.zip": "7f5534b14c7ea3e7de84bd486f489ca3e58cd98d83b8edb10f614dc492122245",
    "research-evidence-50459948888-1.zip": "2ac824425d7dd1c0bf0293ae84e5da4a7f53c5e058574eaf8ff8395d954fb579",
    "research-evidence-50460134768-1.zip": "dd629a819533955cf1ac0c27a15092594faf5f70196e068ebc8cda56f0820ea4",
    "research-evidence-50460171583-1.zip": "78b768d9331786e2090a24af56f462f8b9123a1e7d2b849a7d276fc9e7e8970b",
    "expression-outputs-50505715449-1.zip": "835643f9ca716539e98a0ec7dd8104c7efd4dcbb976b44d62833296ae0f31222",
    ABI: "30f7037d1b22d2025fb6bbee3e0220be044d41e2ea217ebfcbbcc4ade3419e8e",
    ARM: "fc90b8bf4c4d607c16d7fee593de3a5852843c2b692e947e724992f1e59013ab",
    PROOF: "fb9b72c51ce704402c0685ac0eb1feabe7010a4291921531e846199c91dc1518",
}
REQUIRED = {
    "research-evidence-50508504789-1": {"division-50508228622-1.zip"},
    "research-evidence-50506004414-1": {"expression-outputs-50505715449-1.zip"},
    "research-evidence-50460309453-1": {"research-evidence-50459948888-1.zip", "research-evidence-50460134768-1.zip", "research-evidence-50460171583-1.zip"},
    "research-evidence-50477628245-1": {ABI},
    "research-evidence-50477820745-1": {ABI, ARM, PROOF},
}


def recovered_zips(tag, files):
    names = {name for name in files if name.lower().endswith(".zip")}
    if tag in REQUIRED and names != REQUIRED[tag]:
        raise ValueError("recovery inventory")
    records = []
    for name in sorted(names):
        if name not in RECOVERED and not re.fullmatch(r"research-evidence-\d+-\d+\.zip", name):
            raise ValueError("unrecognized ZIP "+name)
        data = files[name]
        digest = hashlib.sha256(data).hexdigest()
        if name in RECOVERED and digest != RECOVERED[name]:
            raise ValueError("recovery digest "+name)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            members = z.namelist()
            if len(members) != len(set(members)) or z.testzip() is not None:
                raise ValueError("duplicate or damaged ZIP member")
            record = dict(name=name, sha256=digest, members=len(members), pinned=name in RECOVERED)
            if name.startswith("research-evidence-"):
                meta = dict(line.split("=",1) for line in z.read("manifest.txt").decode().splitlines()[:4])
                if name != f"research-evidence-{meta['run']}-{meta['attempt']}.zip":
                    raise ValueError("ZIP identity")
                record.update({k:meta[k] for k in ("run","attempt","commit","status")})
            records.append(record)
    return records


def inspect(tag, folder):
    subprocess.run(['gh','release','download',tag,'--repo',os.environ['GITHUB_REPOSITORY'],
                    '--pattern','evidence.tar.gz*','--dir',folder],check=True,timeout=60)
    digest = hashlib.sha256((folder/'evidence.tar.gz').read_bytes()).hexdigest()
    if (folder/'evidence.tar.gz.sha256').read_text().split() != [digest,'evidence.tar.gz']:
        raise ValueError('archive digest')
    if digest != PINNED.get(tag, ADDITIONAL.get(tag, digest)):
        raise ValueError("previously observed digest changed")
    files = {}
    with tarfile.open(folder/'evidence.tar.gz','r:gz') as archive:
        for entry in archive:
            if entry.isdir():
                continue
            key = entry.name.removeprefix('./')
            if key in files or not entry.isfile():
                raise ValueError(key)
            files[key] = archive.extractfile(entry).read()
    manifest = dict(line.split('=',1) for line in files['manifest.txt'].decode().splitlines()[:4])
    if tag != f"research-evidence-{manifest['run']}-{manifest['attempt']}":
        raise ValueError('manifest identity')
    inner = 'SHA256SUMS' in files
    if tag in REQUIRED and tag != "research-evidence-50460309453-1" and "sources.tar.gz" not in files:
        raise ValueError("missing source bundle")
    if not inner and tag not in PINNED:
        raise ValueError('missing member checksums')
    if inner:
        sums = files.pop('SHA256SUMS').decode().splitlines()
        actual = {hashlib.sha256(data).hexdigest()+'  '+key for key,data in files.items()}
        if len(sums) != len(actual) or {line.replace('  ./','  ',1) for line in sums} != actual:
            if (tag == QUARANTINE and manifest['commit'] == 'de978e03525ae162bda7e1047a0698aa2050b25f'
                    and 'source-sha256.txt' not in files and len(sums) == 1
                    and sums[0].endswith('  native-status.txt') and sums[0] in actual):
                return dict(tag=tag, sha256=digest, status='QUARANTINED', inner_checks=False,
                            reason='incomplete source archive and member manifest',
                            replacement='research-evidence-50475848697-1')
            raise ValueError('member digest or inventory')
    if tag == "research-evidence-50508504789-1":
        # Never follow or extract the dangling link in this failed source snapshot.
        if (manifest.get("status") != "failure" or
                manifest.get("commit") != "fb4c660ef73c600eea2104f72677b23816464153" or
                hashlib.sha256(files["sources.tar.gz"]).hexdigest() !=
                "4a9f709e93ff372a525d95ba046f6c74ddb9e2be09e4944ad5a71642f025d7b0" or
                hashlib.sha256(files["source-sha256.txt"]).hexdigest() !=
                "866f8fd730cf5b6192265a1916f87ee4bab0874d4a988b263a945410fc86f1f9"):
            raise ValueError("unexpected failed snapshot")
        return dict(tag=tag,sha256=digest,status="QUARANTINED",inner_checks=True,
                    original_status="failure",recovered=recovered_zips(tag,files),
                    reason="Bytes.antt was a dangling link in sparse checkout")
    sources = {}
    if 'sources.tar.gz' in files:
        with tarfile.open(fileobj=io.BytesIO(files['sources.tar.gz']), mode='r:gz') as nested:
            for entry in nested:
                if entry.isdir():
                    continue
                if not entry.isfile() or entry.name in sources:
                    raise ValueError(entry.name)
                sources[entry.name] = hashlib.sha256(nested.extractfile(entry).read()).hexdigest()
        expected = files['source-sha256.txt'].decode().splitlines()
        if ('.github/workflows/independent-abi.yml' not in sources or
                sorted(expected) != sorted(v+'  '+k for k,v in sources.items())):
            raise ValueError('source inventory')
    recovered = recovered_zips(tag, files)
    if tag != "research-evidence-10-1":
        print(tag, "members",len(files),"inner",inner,"recovered",len(recovered),"sources",len(sources),digest)
    return dict(sources=len(sources), recovered=recovered, tag=tag, sha256=digest, files=len(files), inner_checks=inner, **manifest)


def check_verifier(kind):
    with tempfile.TemporaryDirectory() as tmp, patch('subprocess.run'):
        folder=Path(tmp)
        arc=folder/'evidence.tar.gz'
        meta=b'commit=x\nrun=10\nattempt=1\nstatus=success\n'
        zio=io.BytesIO()
        with zipfile.ZipFile(zio,'w') as z:
            z.writestr('manifest.txt',meta.replace(b'10',b'11' if kind!='zip' else b'12'))
        data={'manifest.txt':meta, 'research-evidence-11-1.zip':zio.getvalue()}
        if kind in ("absent", "substitute", "unexpected", "duplicate"):
            name = "research-evidence-11-1.zip"
            if kind == "absent":
                data.pop(name)
            elif kind == "substitute":
                data[ARM] = data.pop(name)
            elif kind == "unexpected":
                data["unexpected.zip"] = data.pop(name)
            else:
                import warnings
                with warnings.catch_warnings(), zipfile.ZipFile(zio, "a") as z:
                    warnings.simplefilter("ignore", UserWarning)
                    z.writestr("manifest.txt",meta)
                data[name] = zio.getvalue()
        data['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+k+'\n' for k,b in data.items()).encode()
        if kind=='member': data['extra']=b'unlisted'
        with tarfile.open(arc,'w:gz') as t:
            for k,b in data.items():
                f=tarfile.TarInfo(k)
                f.size=len(b)
                t.addfile(f,io.BytesIO(b))
        (folder/'evidence.tar.gz.sha256').write_text(('bad' if kind=='outer' else hashlib.sha256(arc.read_bytes()).hexdigest())+'  evidence.tar.gz\n')
        try:
            if kind == "absent":
                recovered_zips("research-evidence-50477820745-1", data)
            else:
                inspect('research-evidence-10-1' if kind!='identity' else 'research-evidence-12-1',folder)
        except ValueError as e:
            if not kind:
                raise
            print('Rejected',kind,e)
        else:
            if kind:
                raise RuntimeError('Accepted corrupted fixture '+kind)


if __name__ == '__main__':
    for kind in ('','member','zip','identity','outer','absent','substitute','unexpected','duplicate'):
        check_verifier(kind)
    output = Path('evidence/history.json')
    records = []
    expected = set(PINNED) | set(ADDITIONAL) | set(REQUIRED) | {QUARANTINE, 'research-evidence-50476016133-1', 'research-evidence-50476127590-1'}
    lines = subprocess.check_output([
        'gh','api','--paginate',f"repos/{os.environ['GITHUB_REPOSITORY']}/releases?per_page=100",
        '--jq','.[] | select(.draft == false) | .tag_name'
    ],text=True,timeout=60).splitlines()
    observed = {tag for tag in lines if re.fullmatch(r'research-evidence-\d+-\d+',tag)}
    for tag in sorted(expected | observed):
        with tempfile.TemporaryDirectory() as tmp:
            try:
                result = inspect(tag, Path(tmp))
            except Exception as error:
                result = dict(tag=tag, error=str(error))
            records.append(result)
            print(tag, result.get('error',result.get('status')))
            output.write_text(json.dumps(records,indent=2))
    if any('error' in record for record in records):
        raise SystemExit('Historical archive verification failed. Inspect history.json')
