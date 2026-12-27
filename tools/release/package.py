"""Build a portable runtime ZIP, optionally with a reviewed aggregate policy."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

if __package__:
    from .public_policy import approved_bundle, PREFIX, MARKER
else:
    from public_policy import approved_bundle, PREFIX, MARKER

ROOT=Path(__file__).resolve().parents[2]
SCRIPTS=('maps/mp/bots/_bot.gsc','maps/mp/bots/_bot_chat.gsc','maps/mp/bots/_bot_internal.gsc',
         'maps/mp/bots/_bot_script.gsc','maps/mp/bots/_bot_utility.gsc','maps/mp/bots/_menu.gsc',
         'maps/mp/bots/_wp_editor.gsc','maps/mp/bots/waypoints/_custom_map.gsc',
         'scripts/mp/bots.gsc','scripts/mp/bots_adapter_iw4x.gsc','scripts/mp/bots_chat.gsc',
         'scripts/mp/bots_menu.gsc','scripts/mp/bots_wp_editor.gsc')
DOCS=('CHANGELOG.md','CREDITS.md','docs/INSTALL.md','docs/CONFIGURATION.md',
      'scriptdata/bot_personalities.example.csv','scriptdata/waypoints/README.md',
      'config/compatibility.cfg','config/human-like.cfg','config/performance.cfg',
      'config/server.example.cfg','config/situational.example.cfg','docs/SITUATIONAL-INTELLIGENCE.md')


def inventory(root):
    root=Path(root)
    paths=[]
    waypoint_list=(root/'tools/release/waypoints.txt').read_text(encoding='ascii').splitlines()
    if any(not re.fullmatch(r'[a-zA-Z0-9_]+(?:\.gsc)?\.csv', n) for n in waypoint_list):
        raise ValueError('Unsafe waypoint inventory')
    for name,prefix in ([(n,'userraw/') for n in SCRIPTS] +
                        [('scriptdata/waypoints/'+n,'userraw/') for n in waypoint_list] +
                        [(n,'') for n in DOCS]):
        p=root/name
        if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()):
            paths.append((p,prefix+name))
    names={n for _,n in paths}
    if not {'userraw/'+n for n in SCRIPTS} <= names:
        raise ValueError('Missing runtime scripts')
    if not waypoint_list or not {'userraw/scriptdata/waypoints/'+n for n in waypoint_list} <= names:
        raise ValueError('Missing waypoint CSVs')
    if len(names)!=len(paths):
        raise ValueError('Duplicate runtime inventory')
    return sorted(paths,key=lambda item:item[1])


def build(output,root=ROOT,policy=None,approval=None,public_id=None):
    output=Path(output)
    paths=inventory(root)
    files={n:p.read_bytes() for p,n in paths}
    if policy is not None:
        maps={Path(n).name[:-7] for n in files if n.startswith('userraw/scriptdata/waypoints/') and n.endswith('_wp.csv')}
        profiles=approved_bundle(policy,approval,public_id,maps)
        files.update({PREFIX+n:raw for n,raw in profiles.items()})
        files[MARKER]=public_id.encode('ascii')
        files['config/prelearned.cfg']=(f'// Optional public policy; does not enable telemetry.\n'
            f'set bots_learned_policy "1"\nset bots_policy_id "{public_id}"\n'
            'set bots_learned_policy_influence "10"\n').encode('ascii')
    elif approval or public_id:
        raise ValueError('Policy approval/version requires a policy bundle')
    manifest={'format':1,'layout':'loose-userraw','sha256':{n:hashlib.sha256(raw).hexdigest() for n,raw in sorted(files.items())}}
    if policy is not None:
        manifest['public_policy']=public_id
    output.parent.mkdir(parents=True,exist_ok=True)
    def add(z,n,data):
        info=ZipInfo(n,date_time=(1980,1,1,0,0,0))
        info.compress_type=ZIP_DEFLATED; info.external_attr=0o100644<<16
        z.writestr(info,data)
    # Exclusive opening: never unlink a pre-existing output on failure.
    with output.open('xb') as out:
        try:
            with ZipFile(out,'w') as z:
                for n,raw in sorted(files.items()):
                    add(z,n,raw)
                add(z,'manifest.json',json.dumps(manifest,indent=2).encode())
        except BaseException:
            out.close()
            output.unlink(missing_ok=True)
            raise
    with ZipFile(output) as z:
        if z.testzip() is not None or any(hashlib.sha256(z.read(n)).hexdigest()!=sha for n,sha in manifest['sha256'].items()):
            raise ValueError('Runtime verification failed')
    return len(files)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--policy',type=Path,help='Private reviewed policy ZIP from review_policy.py; NOT copied into output')
    p.add_argument('--approve-policy-id',help='Explicit confirmation that this exact reviewed policy passed live review')
    p.add_argument('--public-policy-id',help='Non-identifying public version (e.g. v4-beta1)')
    a=p.parse_args()
    print(f'Packaged {build(a.output,policy=a.policy,approval=a.approve_policy_id,public_id=a.public_policy_id)} files: {a.output}')
