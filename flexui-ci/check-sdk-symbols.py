#!/usr/bin/env python3
"""For every installed Xcode, report which symbols in required-symbols.tsv the tvOS and iOS SDKs
do not export from /usr/lib (Swift runtime, libSystem, libc++, libobjc).

An app built with a newer Xcode binds these symbols strongly; one missing from the OS on the device
is a dyld "Symbol not found" abort before main(). Each SDK's .tbd files list what that OS exports,
so an older Xcode's SDK stands in for the older OS.
"""
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN = re.compile(r"[^\s,\[\]'\"{}]+")


def exported(sdk_root):
    names = set()
    for path in glob.glob(os.path.join(sdk_root, 'usr', 'lib', '**', '*.tbd'), recursive=True):
        with open(path, 'r', errors='replace') as handle:
            names.update(TOKEN.findall(handle.read()))
    return names


def main():
    required = []
    with open(os.path.join(HERE, 'required-symbols.tsv')) as handle:
        for line in handle:
            lib, name = line.rstrip('\n').split('\t')
            required.append((lib, name))
    print('required symbols:', len(required))
    for xcode in sorted(glob.glob('/Applications/Xcode*.app')):
        if os.path.islink(xcode):
            continue
        platforms = os.path.join(xcode, 'Contents', 'Developer', 'Platforms')
        for platform, sdk in (('AppleTVOS', 'AppleTVOS'), ('iPhoneOS', 'iPhoneOS')):
            root = os.path.join(platforms, platform + '.platform', 'Developer', 'SDKs', sdk + '.sdk')
            if not os.path.isdir(root):
                print('==', xcode, platform, 'SDK not installed')
                continue
            version = subprocess.run(
                ['/usr/libexec/PlistBuddy', '-c', 'Print :Version', os.path.join(root, 'SDKSettings.plist')],
                capture_output=True, text=True).stdout.strip()
            names = exported(root)
            missing = [(lib, name) for lib, name in required if name not in names]
            print('==', os.path.basename(xcode), platform, 'SDK', version, 'exports', len(names), 'MISSING', len(missing))
            by_lib = {}
            for lib, name in missing:
                by_lib.setdefault(lib, []).append(name)
            for lib, group in sorted(by_lib.items()):
                print('   ', lib, len(group), ' '.join(group[:60]))
    sys.stdout.flush()


main()
