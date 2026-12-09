#!/usr/bin/env python3
"""Register this local plugin and expose its skills in one workspace; never overwrites skills."""
import argparse,json,os
from pathlib import Path
P=Path(__file__).resolve().parents[1]
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--workspace',required=True,type=Path);ap.add_argument('--link-skills',action='store_true',help='Fallback for hosts without native plugins');a=ap.parse_args();root=a.workspace.resolve()
    if not P.is_relative_to(root):ap.error('Plugin must be inside workspace for a portable local marketplace')
    skills=root/'.agents/skills';skills.mkdir(parents=True,exist_ok=True)
    sources=sorted((P/'skills').iterdir())
    for source in sources:
        dest=skills/source.name
        if (dest.exists() or dest.is_symlink()) and dest.resolve()!=source.resolve():ap.error(f'Refusing to replace existing skill: {dest}')
    catalog=root/'.agents/plugins/marketplace.json';catalog.parent.mkdir(parents=True,exist_ok=True)
    data=json.loads(catalog.read_text()) if catalog.exists() else {'name':'personal-workspace','interface':{'displayName':'Personal Workspace'},'plugins':[]}
    entry={'name':'learning-workbench','source':{'source':'local','path':'./'+P.relative_to(root).as_posix()},'policy':{'installation':'AVAILABLE','authentication':'ON_USE'},'category':'Productivity'}
    existing=[e for e in data['plugins'] if e['name']=='learning-workbench']
    if existing and existing!=[entry]:ap.error('Existing plugin entry differs; review before replacing')
    if not existing:data['plugins'].append(entry)
    if a.link_skills:
        for source in sources:
            dest=skills/source.name
            if not dest.is_symlink():dest.symlink_to(os.path.relpath(source,skills),target_is_directory=True)
    catalog.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print('Registered local marketplace. Workspace skills linked only when --link-skills was requested. No global config changed.')
if __name__=='__main__':main()
