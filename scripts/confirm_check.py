"""Compare accepted confirmations to the unmodified fixed-input route."""
from collections import Counter
from pathlib import Path
import sys
from scripts.phase_check import clock


def compare(original, actual):
    if not original or [k for _,k in original]!=[k for _,k in actual]:
        raise ValueError(('confirmation sequence',len(original),len(actual)))
    return Counter(y-x for (x,_),(y,_) in zip(original,actual))


def confirmations(path):
    return [(v[0],v[11]) for v in clock(path)[0] if v[2]==0x18cb]


if __name__=='__main__':
    original,candidate=map(Path,sys.argv[1:])
    for model in ('dmg','sgb'):
        for label,count in [('east',49),('west',49),('auto',27)]:
            route=f'{label}-{model}'
            baseline=confirmations(original/route)
            if len(baseline)!=count:raise ValueError(route)
            print(route,count,dict(compare(baseline,confirmations(candidate/route))))
