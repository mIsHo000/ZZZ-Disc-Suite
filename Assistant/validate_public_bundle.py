"""Fail closed if a public build contains or requires a debug/JIT framework.
This check is not a license grant or a complete dependency audit.
"""
import sys
from pathlib import Path
from widget_install import bundle_info, candidates_for, dependency_plan


def validate(folder):
    info = bundle_info(folder)
    candidates = candidates_for(folder)
    all_packages = [info.package] + candidates
    def blocked(name):
        n = name.casefold()
        return 'debug' in n or n.startswith(('microsoft.net.coreframework','microsoft.net.coreruntime'))
    for package in all_packages:
        if blocked(package.name) or any(blocked(dep.name) for dep in package.dependencies):
            raise ValueError(f'Public candidate contains or requires a debug/JIT framework: {package.name}')
    plan = dependency_plan(info.package, candidates, [])
    print('Public candidate dependency closure (still requires license review):')
    for p in plan:
        print(p.name, '.'.join(map(str,p.version)), p.architecture)
    return plan

if __name__ == '__main__':
    validate(Path(sys.argv[1]))
