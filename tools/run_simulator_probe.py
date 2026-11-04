#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the same DEX in the dedicated E2 App, checking installed and loaded identities."""
import hashlib
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import time
import uuid
from simulator_evidence import LIBRARIES, assess
ROOT=Path(__file__).resolve().parents[1]
BUNDLE='dev.twoyi.artlab'
NAME='ART Apple E2'
def sim(*args):return subprocess.check_output(['xcrun','simctl',*map(str,args)],text=True).strip()
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def main():
    device_record=ROOT/'build/simulator-device.json'
    if device_record.exists():record=json.loads(device_record.read_text())
    else:
        runtime='com.apple.CoreSimulator.SimRuntime.iOS-27-2'
        udid=sim('create',NAME,'com.apple.CoreSimulator.SimDeviceType.iPhone-17',runtime)
        record={'name':NAME,'udid':udid,'runtime':runtime};device_record.write_text(json.dumps(record,indent=2)+'\n')
    devices=json.loads(sim('list','devices','available','-j'))['devices']
    matches=[d for ds in devices.values() for d in ds if d['udid']==record['udid']]
    if len(matches)!=1 or matches[0]['name']!=NAME:raise ValueError('refusing a non-artlab Simulator')
    udid=record['udid']
    if matches[0]['state']!='Booted':sim('boot',udid)
    # OS boot is setup, not the Java probe's deadline. Never target "booted".
    subprocess.run(['xcrun','simctl','bootstatus',udid,'-b'],check=True,timeout=120,capture_output=True)
    package_path=Path(json.loads((ROOT/'build/simulator/latest-package.json').read_text())['manifest'])
    package=json.loads(package_path.read_text());app=Path(package['app'])
    if package['libraries'] != LIBRARIES:raise ValueError('incomplete native-library manifest')
    if plistlib.loads((app/'Info.plist').read_bytes())['CFBundleIdentifier']!=BUNDLE:raise ValueError('bundle mismatch')
    if not app.resolve().is_relative_to((ROOT/'build/simulator/packages').resolve()):raise ValueError('app outside isolated packages')
    sim('install',udid,app)
    installed=Path(sim('get_app_container',udid,BUNDLE,'app'))
    mismatches=[n for n,digest in package['files'].items() if not (installed/n).is_file() or sha(installed/n)!=digest]
    if mismatches:raise ValueError('installed bytes differ: '+repr(mismatches))
    data=Path(sim('get_app_container',udid,BUNDLE,'data'))
    run_id=str(uuid.uuid4()).upper();run=data/'Documents/runs'/run_id
    evidence=ROOT/'evidence/e2-runs'/run_id;evidence.mkdir(parents=True)
    stdout=evidence/'launch.stdout';stderr=evidence/'launch.stderr';stdout.touch();stderr.touch()
    launch=sim('launch','--terminate-running-process','--stdout='+str(stdout),'--stderr='+str(stderr),
               udid,BUNDLE,'--run-id',run_id)
    deadline=time.monotonic()+30
    while time.monotonic()<deadline and not (run/'result.json').exists():time.sleep(0.2)
    timed_out=not (run/'result.json').exists()
    for name in ['start.json','result.json','run.log']:
        if (run/name).is_file():shutil.copy2(run/name,evidence/name)
    result=json.loads((evidence/'result.json').read_text()) if (evidence/'result.json').exists() else {}
    log=(evidence/'run.log').read_text(errors='replace') if (evidence/'run.log').exists() else ''
    assessment=assess(result,log,run_id,installed,timed_out)
    passed=assessment['pass']
    receipt={'E2_pass':passed,'device':record,'run_id':run_id,'launch':launch,'package_manifest':str(package_path),
       'installed_bundle':str(installed),'installed_files_verified':len(package['files']),
       'loaded_library_identity':assessment['loaded_library_identity'],
       'evidence_checks':assessment['checks'],'moving_gc':assessment['moving_gc'],'timeout_seconds':30,'timed_out':timed_out,
       'probe_return_code':result.get('return_code'),'app_process_exit_claimed':False,
       'evidence':str(evidence)}
    (evidence/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (ROOT/'build/simulator/latest-run.json').write_text(json.dumps({'receipt':str(evidence/'receipt.json')},indent=2)+'\n')
    if timed_out:subprocess.run(['xcrun','simctl','terminate',udid,BUNDLE],capture_output=True)
    print(json.dumps(receipt,indent=2));print(log[-14000:]);raise SystemExit(0 if passed else 1)
if __name__=='__main__':main()
