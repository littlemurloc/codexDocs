"""Partition existing Body morph deltas. Unit part multipliers reconstruct the original motion."""
import numpy as np


def partition_body(name, base, target):
    x,y,z=(base*1000).T
    h=np.abs(x)
    delta=target-base

    def smooth(value):
        t=np.clip(value,0,1)
        return t*t*(3-2*t)

    def gaussian(cx,cz,wx,wz):
        return np.exp(-((h-cx)/wx)**2-((z-cz)/wz)**2)

    lr=smooth(.5+x/10)
    if name.endswith(('_Eyes','_Eyelids')):
        top=smooth((z-781)/12)
        gates={'UpperLid_L':lr*top, 'LowerLid_L':lr*(1-top),
               'UpperLid_R':(1-lr)*top,'LowerLid_R':(1-lr)*(1-top)}
    else:
        # Broad, feathered areas avoid steps where adjoining part controls meet.
        nose=smooth((z-743)/10)*gaussian(4,754,10,13)
        corner=gaussian(17,742,8,9)
        cheek=smooth((h-13)/13)*gaussian(24,753,20,22)
        upper=smooth((z-738)/9)
        centre=np.maximum(.03,1-np.maximum.reduce([nose,corner,cheek]))
        gates={'UpperLip':centre*upper, 'LowerLipChin':centre*(1-upper),
               'NosePhiltrum':nose, 'Corner_L':corner*lr, 'Corner_R':corner*(1-lr),
               'Cheek_L':cheek*lr,'Cheek_R':cheek*(1-lr)}
        if name=='SingleCorner':
            # Only the existing active side exposes corner and cheek controls.
            gates['UpperLip']+=gates.pop('Corner_R')+gates.pop('Cheek_R')
    norm=sum(gates.values())
    return [(name+'__'+part,base+delta*(gate/norm)[:,None]) for part,gate in gates.items()
            if np.max(np.abs(delta*(gate/norm)[:,None]))>1e-9]
